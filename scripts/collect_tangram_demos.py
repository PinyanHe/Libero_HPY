"""
Modified from robosuite example scripts.
A script to collect a batch of human demonstrations that can be used
to generate a learning curriculum.
"""

import torch
import argparse
import cv2
import datetime
import h5py
import init_path
import json
import numpy as np
import os
import robosuite as suite
import time
from glob import glob
from robosuite import load_controller_config
from robosuite.wrappers import DataCollectionWrapper, VisualizationWrapper
from robosuite.utils.input_utils import input2action

import libero.libero.envs.bddl_utils as BDDLUtils
from libero.libero.envs import *
from termcolor import colored

# -----------------------------------------------------------------------------
# 新增辅助函数：计算七巧板得分
# -----------------------------------------------------------------------------
def calculate_current_score(env):
    """
    计算当前拼图的完成度百分比。
    标准：
    1. 积木在底板 XY 范围内。
    2. 积木高度 Z 足够低（没有重叠）。
    """
    # 1. 尝试解包环境以获取 sim 对象 (处理各类 Wrapper)
    base_env = env
    while hasattr(base_env, "env"):
        base_env = base_env.env
    
    sim = base_env.sim
    
    # 2. 定义物体名称 (对应 BDDL 中的名字 + _main 后缀)
    # 注意：这些名字必须与你的 XML/BDDL 定义一致
    board_name = "puzzle_board_main"
    piece_names = ["block_sq_main", "block_tri1_main", "block_tri2_main"]
    
    try:
        # 3. 获取底板位置
        board_id = sim.model.body_name2id(board_name)
        board_pos = sim.data.body_xpos[board_id]
        
        # 设定判定阈值 (与 Environment 类中的逻辑保持一致)
        # 假设底板内径范围 +/- 0.08 (X) 和 +/- 0.05 (Y)
        board_x_min = board_pos[0] - 0.08
        board_x_max = board_pos[0] + 0.08
        board_y_min = board_pos[1] - 0.05
        board_y_max = board_pos[1] + 0.05
        
        # Z轴阈值：底板高度 + 容差 (防止堆叠)
        # 0.025 是经验值 (底板厚度 + 一块积木厚度 + 少量空隙)
        z_threshold = board_pos[2] + 0.025 

        success_count = 0
        total_pieces = len(piece_names)

        for name in piece_names:
            bid = sim.model.body_name2id(name)
            pos = sim.data.body_xpos[bid]
            
            # Check A: XY 范围
            in_xy = (board_x_min < pos[0] < board_x_max) and \
                    (board_y_min < pos[1] < board_y_max)
            
            # Check B: Z 高度 (平铺)
            low_z = (pos[2] - board_pos[2]) < 0.025 # 相对高度差小于 2.5cm

            if in_xy and low_z:
                success_count += 1
        
        score_percent = (success_count / total_pieces) * 100.0
        return score_percent, success_count, total_pieces

    except Exception as e:
        # 如果找不到物体 (名字不对)，返回 0 并打印一次警告
        # print(f"Scoring Error: {e}") 
        return 0.0, 0, 3


# -----------------------------------------------------------------------------
# 主采集函数
# -----------------------------------------------------------------------------
def collect_human_trajectory(
    env, device, arm, env_configuration, problem_info, remove_directory=[], init_states=None, demo_index=0
):
    """
    Use the device (keyboard or SpaceNav 3D mouse) to collect a demonstration.
    """

    reset_success = False
    while not reset_success:
        try:
            env.reset()

            # --- 修改点: 安全加载初始状态 ---
            if init_states is not None and len(init_states) > 0:
                state = init_states[demo_index % len(init_states)]
                if isinstance(state, torch.Tensor):
                    state = state.cpu().numpy()
                env.sim.set_state_from_flattened(state)
                env.sim.forward()
                # print(f"  -> Forced init state from file (idx {demo_index})")
            # -----------------------------

            reset_success = True
        except:
            continue

    env.render()
    task_completion_hold_count = -1 
    device.start_control()

    saving = True
    count = 0

    print("\nStarting Collection... (Press ESC to stop, or complete the task)")

    while True:
        count += 1
        # Set active robot
        active_robot = (
            env.robots[0]
            if env_configuration == "bimanual"
            else env.robots[arm == "left"]
        )

        # Get the newest action
        action, grasp = input2action(
            device=device,
            robot=active_robot,
            active_arm=arm,
            env_configuration=env_configuration,
        )

        if action is None:
            print("\nBreak")
            saving = False
            break

        env.step(action)
        
        # --- 修改点: 实时计算并显示分数 ---
        score, placed, total = calculate_current_score(env)
        
        # 使用 \r 使得打印在同一行刷新，不会刷屏
        # 绿色显示分数，看起来更直观
        score_msg = colored(f"Score: {score:.1f}% ({placed}/{total} blocks)", "yellow", attrs=["bold"])
        print(f"\rStep: {count} | {score_msg}", end="")
        # -------------------------------

        env.render()

        # Check success logic
        if task_completion_hold_count == 0:
            break

        # 这里的 _check_success 是 Environment 类自带的逻辑
        if env._check_success():
            if task_completion_hold_count > 0:
                task_completion_hold_count -= 1
            else:
                task_completion_hold_count = 10
        else:
            task_completion_hold_count = -1

    print(f"\nEpisode length: {count}")
    
    if not saving:
        remove_directory.append(env.ep_directory.split("/")[-1])
    env.close()
    return saving


def gather_demonstrations_as_hdf5(
    directory, out_dir, env_info, args, remove_directory=[]
):
    """
    Gathers the demonstrations saved in @directory into a single hdf5 file.
    """
    hdf5_path = os.path.join(out_dir, "demo.hdf5")
    f = h5py.File(hdf5_path, "w")

    grp = f.create_group("data")

    num_eps = 0
    env_name = None 

    for ep_directory in os.listdir(directory):
        if ep_directory in remove_directory:
            continue
        state_paths = os.path.join(directory, ep_directory, "state_*.npz")
        states = []
        actions = []

        for state_file in sorted(glob(state_paths)):
            dic = np.load(state_file, allow_pickle=True)
            env_name = str(dic["env"])

            states.extend(dic["states"])
            for ai in dic["action_infos"]:
                actions.append(ai["actions"])

        if len(states) == 0:
            continue

        del states[-1]
        assert len(states) == len(actions)

        num_eps += 1
        ep_data_grp = grp.create_group("demo_{}".format(num_eps))

        xml_path = os.path.join(directory, ep_directory, "model.xml")
        with open(xml_path, "r") as fxml:
            xml_str = fxml.read()
        ep_data_grp.attrs["model_file"] = xml_str

        ep_data_grp.create_dataset("states", data=np.array(states))
        ep_data_grp.create_dataset("actions", data=np.array(actions))

    now = datetime.datetime.now()
    grp.attrs["date"] = "{}-{}-{}".format(now.month, now.day, now.year)
    grp.attrs["time"] = "{}:{}:{}".format(now.hour, now.minute, now.second)
    grp.attrs["repository_version"] = suite.__version__
    grp.attrs["env"] = env_name
    grp.attrs["env_info"] = env_info

    grp.attrs["problem_info"] = json.dumps(problem_info)
    grp.attrs["bddl_file_name"] = args.bddl_file
    grp.attrs["bddl_file_content"] = str(open(args.bddl_file, "r", encoding="utf-8"))

    f.close()


if __name__ == "__main__":
    print("\n[DEBUG] 开始检查对象注册表...")
    try:
        from libero.libero.envs.base_object import REGISTERED_OBJECTS
        print(f"[DEBUG] 当前已注册的物体数量: {len(REGISTERED_OBJECTS)}")
        
        # 强制导入一次，看看会不会变化
        from libero.libero.envs.objects.custom_generated_objects import TangramTriangle
        print(f"[DEBUG] 显式导入 TangramTriangle 类: {TangramTriangle}")
        print(f"[DEBUG] TangramTriangle.category_name: {TangramTriangle.category_name}")
        
        if "tangram_triangle" in REGISTERED_OBJECTS:
            print("[DEBUG] ✅ 'tangram_triangle' 存在于注册表中！")
            print(f"[DEBUG] 对应的类是: {REGISTERED_OBJECTS['tangram_triangle']}")
        else:
            print("[DEBUG] ❌ 警告: 'tangram_triangle' 不在注册表中！")
            print("[DEBUG] 打印部分注册表键值用于比对:")
            keys = list(REGISTERED_OBJECTS.keys())
            print(keys[:10], "..." if len(keys)>10 else "")
            
    except Exception as e:
        print(f"[DEBUG] 检查过程出错: {e}")
    print("[DEBUG] 检查结束\n")
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=str, default="demonstration_data")
    parser.add_argument("--robots", nargs="+", type=list, default=["Panda"])
    parser.add_argument("--config", type=str, default="single-arm-opposed")
    parser.add_argument("--arm", type=str, default="right")
    parser.add_argument("--camera", type=str, default="agentview")
    parser.add_argument("--controller", type=str, default="OSC_POSE")
    parser.add_argument("--device", type=str, default="spacemouse")
    parser.add_argument("--pos-sensitivity", type=float, default=1.5)
    parser.add_argument("--rot-sensitivity", type=float, default=1.5)
    parser.add_argument("--num-demonstration", type=int, default=50)
    parser.add_argument("--bddl-file", type=str, default=None)
    # 允许 init-file 为空
    parser.add_argument("--init-file", type=str, default=None, help="Path to .init or .pruned_init file")
    
    parser.add_argument("--task-id", type=int)
    parser.add_argument("--vendor-id", type=int, default=9583)
    parser.add_argument("--product-id", type=int, default=50734)

    args = parser.parse_args()

    controller_config = load_controller_config(default_controller=args.controller)

    config = {
        "robots": args.robots,
        "controller_configs": controller_config,
    }

    assert os.path.exists(args.bddl_file)
    problem_info = BDDLUtils.get_problem_info(args.bddl_file)

    problem_name = problem_info["problem_name"]
    domain_name = problem_info["domain_name"]
    language_instruction = problem_info["language_instruction"]
    text = colored(language_instruction, "red", attrs=["bold"])
    print("Goal of the following task: ", text)
    instruction = colored("Hit any key to proceed to data collection ...", "green", attrs=["reverse", "blink"])
    print(instruction)
    input()

    if "TwoArm" in problem_name:
        config["env_configuration"] = args.config
    print(language_instruction)
    
    # 初始化环境
    env = TASK_MAPPING[problem_name](
        bddl_file_name=args.bddl_file,
        **config,
        has_renderer=True,
        has_offscreen_renderer=False,
        render_camera=args.camera,
        ignore_done=True,
        use_camera_obs=False,
        reward_shaping=True,
        control_freq=20,
    )

    env = VisualizationWrapper(env)
    env_info = json.dumps(config)
    
    tmp_directory = "demonstration_data/tmp/{}_ln_{}/{}".format(
        problem_name,
        language_instruction.replace(" ", "_").strip('""'),
        str(time.time()).replace(".", "_"),
    )

    env = DataCollectionWrapper(env, tmp_directory)

    # Initialize device
    if args.device == "keyboard":
        from robosuite.devices import Keyboard
        device = Keyboard(pos_sensitivity=args.pos_sensitivity, rot_sensitivity=args.rot_sensitivity)
        if hasattr(env.viewer, "add_keypress_callback"):
            env.viewer.add_keypress_callback(device.on_press)
        if hasattr(env.viewer, "add_keyup_callback"):
            env.viewer.add_keyup_callback(device.on_release)
        if hasattr(env.viewer, "add_keyrepeat_callback"):
            env.viewer.add_keyrepeat_callback(device.on_press)
            env.viewer.add_keyup_callback(device.on_release)
            env.viewer.add_keyrepeat_callback(device.on_press)
    elif args.device == "spacemouse":
        from robosuite.devices import SpaceMouse
        device = SpaceMouse(args.vendor_id, args.product_id, pos_sensitivity=args.pos_sensitivity, rot_sensitivity=args.rot_sensitivity)
    else:
        raise Exception("Invalid device choice: choose either 'keyboard' or 'spacemouse'.")

    # 创建保存目录
    t1, t2 = str(time.time()).split(".")
    new_dir = os.path.join(
        args.directory,
        f"{domain_name}_ln_{problem_name}_{t1}_{t2}_" + language_instruction.replace(" ", "_").strip('""'),
    )
    os.makedirs(new_dir)

    # 加载初始状态 (如果提供了文件)
    init_states = None
    if args.init_file is not None and os.path.exists(args.init_file):
        print(f"Loading init states from: {args.init_file}")
        init_states = torch.load(args.init_file)
    else:
        print("No init file provided (or not found). Using random initialization from BDDL.")

    remove_directory = []
    i = 0
    while i < args.num_demonstration:
        print(f"\n--- Collecting Demo {i+1}/{args.num_demonstration} ---")
        saving = collect_human_trajectory(
            env, device, args.arm, args.config, problem_info, remove_directory, init_states, i
        )
        if saving:
            print(remove_directory)
            gather_demonstrations_as_hdf5(tmp_directory, new_dir, env_info, args, remove_directory)
            i += 1