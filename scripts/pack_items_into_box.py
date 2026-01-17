"""
Modified from robosuite example scripts.
A script to collect a batch of human demonstrations that can be used
to generate a learning curriculum (see `demo_learning_curriculum.py`).

The demonstrations can be played back using the `playback_demonstrations_from_pkl.py`
script.

"""
import torch  # <--- 修改点 1: 添加 torch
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

def calculate_packing_score(env):
    """
    计算收纳质量分数。
    规则：
    1. 找到箱子上沿的高度 (Box Center Z + Half Height)。
    2. 找到所有物品中 Z 坐标最高的那个。
    3. 如果最高物品 Z <= 箱子上沿，得 100 分。
    4. 如果超出，每超出 1cm 扣除一定分数（例如 10分）。
    """
    # 1. 定义对象名称 (必须与 BDDL/XML 中的名称一致)
    box_name = "sorting_box_1"
    # 注意：在 MuJoCo 中，物体的主体 body 通常叫 "物体名_main"
    box_body_name = f"{box_name}_main"
    
    item_names = [
        "milk_1", "yellow_book_1", "bbq_sauce_1", 
        "cream_cheese_1", "white_bowl_1", "plate_1", 
        "red_coffee_mug_1", "wine_bottle_1", "basket_1", "black_ball_1"
    ]
    
    sim = env.sim
    
    # 2. 获取箱子信息
    try:
        box_id = sim.model.body_name2id(box_body_name)
        box_pos = sim.data.body_xpos[box_id] # [x, y, z]
        box_center_z = box_pos[2]
        # 我们之前定义的盒子半高是 0.06 (全高 12cm)
        box_top_z = box_center_z + 0.06 
    except Exception as e:
        print(f"Warning: Could not find box body '{box_body_name}': {e}")
        return 0.0

    # 3. 寻找所有物品的最高点
    max_item_z = -999.0
    highest_item_name = ""

    for name in item_names:
        body_name = f"{name}_main"
        try:
            bid = sim.model.body_name2id(body_name)
            pos = sim.data.body_xpos[bid]
            z = pos[2]
            
            # 简单的近似：加上物体自身的半高会更准，但用中心点 Z 也可以
            # 这里我们假设用中心点 Z 做判定，或者你可以给每个物体加一个 estimated radius
            # 为了简单，我们暂且用物体中心 Z
            if z > max_item_z:
                max_item_z = z
                highest_item_name = name
        except:
            pass # 可能有些物体名字不对，跳过

    # 4. 计算分数
    # 超出高度 (Overshoot)
    overshoot = max_item_z - box_top_z
    
    if overshoot <= 0:
        # 完美收纳：所有物品中心都在箱口以下
        score = 100.0
        print(f"\n[Scoring] Perfect! All items below rim. (Highest: {highest_item_name})")
    else:
        # 扣分制：每超出 1cm (0.01m) 扣 20 分，最低 0 分
        penalty = (overshoot / 0.01) * 20.0
        score = max(0.0, 100.0 - penalty)
        print(f"\n[Scoring] Penalty! {highest_item_name} is {overshoot*100:.2f}cm above rim. Score: {score:.1f}")

    return score


def collect_human_trajectory(
    env, device, arm, env_configuration, problem_info, remove_directory=[], init_states=None, demo_index=0
):  # <--- 修改点 2: 增加 init_states 和 demo_index 参数
    """
    Use the device (keyboard or SpaceNav 3D mouse) to collect a demonstration.
    The rollout trajectory is saved to files in npz format.
    Modify the DataCollectionWrapper wrapper to add new fields or change data formats.

    Args:
        env (MujocoEnv): environment to control
        device (Device): to receive controls from the device
        arms (str): which arm to control (eg bimanual) 'right' or 'left'
        env_configuration (str): specified environment configuration
    """

    reset_success = False
    while not reset_success:
        try:
            env.reset()

            # <--- 修改点 3: 强制加载初始状态 --->
            if init_states is not None:
                # 循环使用状态 (防止演示数量 > 50)
                state = init_states[demo_index % len(init_states)]
                
                # 如果是 Tensor 转 numpy
                if isinstance(state, torch.Tensor):
                    state = state.cpu().numpy()
                
                # 强制设置物理引擎状态
                env.sim.set_state_from_flattened(state)
                env.sim.forward()
                print(f"  -> Forced init state from file (idx {demo_index})")
            # <--------------------------------->

            reset_success = True
        except:
            continue

    # ID = 2 always corresponds to agentview
    env.render()

    task_completion_hold_count = (
        -1
    )  # counter to collect 10 timesteps after reaching goal
    device.start_control()

    # Loop until we get a reset from the input or the task completes
    saving = True
    count = 0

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

        # If action is none, then this a reset so we should break
        if action is None:
            print("Break")
            saving = False
            break
        # Run environment step

        env.step(action)
        env.render()
        # Also break if we complete the task
        if task_completion_hold_count == 0:
            break

        # state machine to check for having a success for 10 consecutive timesteps
        if env._check_success():
            if task_completion_hold_count > 0:
                # 在判定为成功的一瞬间（或者倒数几帧），打印分数给操作者看
                if task_completion_hold_count == 10: # 只在第一次检测到成功时打印
                    current_score = calculate_packing_score(env)
                    print(colored(f" >>> Current Packing Score: {current_score:.2f} <<< ", "yellow", attrs=["bold"]))
                task_completion_hold_count -= 1  # latched state, decrement count
            else:
                task_completion_hold_count = 10  # reset count on first success timestep
        else:
            task_completion_hold_count = -1  # null the counter if there's no success

    print(count)
    # cleanup for end of data collection episodes
    if not saving:
        remove_directory.append(env.ep_directory.split("/")[-1])
    env.close()
    return saving


def gather_demonstrations_as_hdf5(
    directory, out_dir, env_info, args, remove_directory=[]
):
    """
    Gathers the demonstrations saved in @directory into a
    single hdf5 file.

    The strucure of the hdf5 file is as follows.

    data (group)
        date (attribute) - date of collection
        time (attribute) - time of collection
        repository_version (attribute) - repository version used during collection
        env (attribute) - environment name on which demos were collected

        demo1 (group) - every demonstration has a group
            model_file (attribute) - model xml string for demonstration
            states (dataset) - flattened mujoco states
            actions (dataset) - actions applied during demonstration

        demo2 (group)
        ...

    Args:
        directory (str): Path to the directory containing raw demonstrations.
        out_dir (str): Path to where to store the hdf5 file.
        env_info (str): JSON-encoded string containing environment information,
            including controller and robot info
    """

    hdf5_path = os.path.join(out_dir, "demo.hdf5")
    f = h5py.File(hdf5_path, "w")

    # store some metadata in the attributes of one group
    grp = f.create_group("data")

    num_eps = 0
    env_name = None  # will get populated at some point

    for ep_directory in os.listdir(directory):
        # print(ep_directory)
        if ep_directory in remove_directory:
            # print("Skipping")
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

        # Delete the first actions and the last state. This is because when the DataCollector wrapper
        # recorded the states and actions, the states were recorded AFTER playing that action.
        del states[-1]
        assert len(states) == len(actions)

        num_eps += 1
        ep_data_grp = grp.create_group("demo_{}".format(num_eps))

        # store model xml as an attribute
        xml_path = os.path.join(directory, ep_directory, "model.xml")
        with open(xml_path, "r") as f:
            xml_str = f.read()
        ep_data_grp.attrs["model_file"] = xml_str

        # write datasets for states and actions
        ep_data_grp.create_dataset("states", data=np.array(states))
        ep_data_grp.create_dataset("actions", data=np.array(actions))

    # write dataset attributes (metadata)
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
    # Arguments
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--directory",
        type=str,
        default="demonstration_data",
    )
    parser.add_argument(
        "--robots",
        nargs="+",
        type=list,
        default=["Panda"],
        help="Which robot(s) to use in the env",
    )
    parser.add_argument(
        "--config",
        type=str,
        default="single-arm-opposed",
        help="Specified environment configuration if necessary",
    )
    parser.add_argument(
        "--arm",
        type=str,
        default="right",
        help="Which arm to control (eg bimanual) 'right' or 'left'",
    )
    parser.add_argument(
        "--camera",
        type=str,
        default="agentview",
        help="Which camera to use for collecting demos",
    )
    parser.add_argument(
        "--controller",
        type=str,
        default="OSC_POSE",
        help="Choice of controller. Can be 'IK_POSE' or 'OSC_POSE'",
    )
    parser.add_argument("--device", type=str, default="spacemouse")
    parser.add_argument(
        "--pos-sensitivity",
        type=float,
        default=1.5,
        help="How much to scale position user inputs",
    )
    parser.add_argument(
        "--rot-sensitivity",
        type=float,
        default=1.5,
        help="How much to scale rotation user inputs",
    )
    parser.add_argument(
        "--num-demonstration",
        type=int,
        default=50,
        help="How much to scale rotation user inputs",
    )
    parser.add_argument("--bddl-file", type=str, default=None)
    # <--- 修改点 4: 添加 init-file 参数
    parser.add_argument("--init-file", type=str, default=None, help="Path to .init or .pruned_init file")
    
    parser.add_argument("--task-id", type=int)

    parser.add_argument("--vendor-id", type=int, default=9583)
    parser.add_argument("--product-id", type=int, default=50734)

    args = parser.parse_args()

    # Get controller config
    controller_config = load_controller_config(default_controller=args.controller)

    # Create argument configuration
    config = {
        "robots": args.robots,
        "controller_configs": controller_config,
    }

    assert os.path.exists(args.bddl_file)
    problem_info = BDDLUtils.get_problem_info(args.bddl_file)
    # Check if we're using a multi-armed environment and use env_configuration argument if so

    # Create environment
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

    # Wrap this with visualization wrapper
    env = VisualizationWrapper(env)

    # Grab reference to controller config and convert it to json-encoded string
    env_info = json.dumps(config)

    # wrap the environment with data collection wrapper
    tmp_directory = "demonstration_data/tmp/{}_ln_{}/{}".format(
        problem_name,
        language_instruction.replace(" ", "_").strip('""'),
        str(time.time()).replace(".", "_"),
    )

    env = DataCollectionWrapper(env, tmp_directory)

    # initialize device
    if args.device == "keyboard":
        from robosuite.devices import Keyboard

        device = Keyboard(
            pos_sensitivity=args.pos_sensitivity, rot_sensitivity=args.rot_sensitivity
        )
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

        device = SpaceMouse(
            args.vendor_id,
            args.product_id,
            pos_sensitivity=args.pos_sensitivity,
            rot_sensitivity=args.rot_sensitivity,
        )
    else:
        raise Exception(
            "Invalid device choice: choose either 'keyboard' or 'spacemouse'."
        )

    # make a new timestamped directory
    t1, t2 = str(time.time()).split(".")
    new_dir = os.path.join(
        args.directory,
        f"{domain_name}_ln_{problem_name}_{t1}_{t2}_"
        + language_instruction.replace(" ", "_").strip('""'),
    )
    os.makedirs(new_dir)

    # collect demonstrations
    
    # <--- 修改点 5: 在主循环前加载 init 文件 --->
    init_states = None
    if args.init_file is not None and os.path.exists(args.init_file):
        print(f"Loading init states from: {args.init_file}")
        init_states = torch.load(args.init_file)
    # <----------------------------------------->

    remove_directory = []
    i = 0
    while i < args.num_demonstration:
        print(i)
        # 传递 init_states 和 i 给函数
        saving = collect_human_trajectory(
            env, device, args.arm, args.config, problem_info, remove_directory, init_states, i
        )
        if saving:
            print(remove_directory)
            gather_demonstrations_as_hdf5(
                tmp_directory, new_dir, env_info, args, remove_directory
            )
            i += 1