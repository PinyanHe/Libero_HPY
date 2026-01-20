import os
import numpy as np
import torch
from libero.libero.envs import OffScreenRenderEnv

# ================= 配置区域 =================

# 1. 你的 BDDL 文件路径
# 【注意】确保这个 BDDL 文件的 ranges 足够宽松，能让 env.reset() 成功运行至少一次
BDDL_FILE = "libero/libero/bddl_files/my_libero/TABLETOP_SCENE1_pack_items_into_white_storage_box.bddl"

# 2. 输出文件路径
# 为了符合你的仓库习惯，我们使用 .pruned_init 后缀
OUTPUT_DIR = "libero/libero/init_files/my_libero"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "TABLETOP_SCENE1_pack_items_into_white_storage_box.pruned_init")

# 3. 完美布局坐标 (X, Y, Yaw)
# 这些坐标保证了物体紧凑且不穿模
FIXED_LAYOUT = {
    # 容器
    "sorting_box_1":    [-0.20,  0.00,  0.0],
    "basket_1":         [-0.25, -0.35,  0.0],
    
    # 左侧物品
    "milk_1":           [-0.30, -0.23,  1.57],  # 旋转 90 度
    "yellow_book_1":    [-0.10, -0.27,  0.0],
    
    # 右侧物品
    "bbq_sauce_1":      [-0.30,  0.25,  0.0],
    "cream_cheese_1":   [-0.10,  0.25,  0.0],
    "red_coffee_mug_1": [-0.20,  0.33,  0.0],

    # 前排 (紧贴盒子)
    "plate_1":          [ 0.08, -0.09,  0.0],
    "white_bowl_1":     [ 0.08,  0.09,  0.0],

    # 后排
    "wine_bottle_1":    [ 0.18, -0.09,  0.0],
    "black_ball_1":     [ 0.18,  0.09,  0.0],
}

# ================= 核心逻辑 =================

def find_free_joint_qpos_addr(sim, obj_name: str) -> int:
    """寻找物体 FreeJoint 的 qpos 地址 (7维: xyz + quat)"""
    # 策略1: 精确/模糊匹配
    hits = []
    for j in range(sim.model.njnt):
        jname = sim.model.joint(j).name
        if jname and obj_name in jname:
            hits.append(j)
    
    # 策略2: 前缀匹配 (处理 robosuite 自动添加后缀的情况)
    if not hits:
        for j in range(sim.model.njnt):
            jname = sim.model.joint(j).name
            if jname and jname.startswith(obj_name):
                hits.append(j)
    
    if not hits:
        raise RuntimeError(f"Cannot find joint for object: '{obj_name}'. Check your XML/BDDL names.")

    # 在匹配到的关节中，优先找 Free Joint (type==0)
    target_idx = hits[0]
    for idx in hits:
        if sim.model.jnt_type[idx] == 0:
            target_idx = idx
            break
            
    return int(sim.model.jnt_qposadr[target_idx])

def find_free_joint_qvel_addr(sim, obj_name: str) -> int:
    """寻找物体 FreeJoint 的 qvel 地址 (6维: 速度)"""
    # 逻辑同上，只是找 qvel
    hits = []
    for j in range(sim.model.njnt):
        jname = sim.model.joint(j).name
        if jname and obj_name in jname:
            hits.append(j)
    
    if not hits:
        for j in range(sim.model.njnt):
            jname = sim.model.joint(j).name
            if jname and jname.startswith(obj_name):
                hits.append(j)

    if not hits:
        raise RuntimeError(f"Cannot find joint qvel for: '{obj_name}'")

    target_idx = hits[0]
    for idx in hits:
        if sim.model.jnt_type[idx] == 0:
            target_idx = idx
            break
            
    return int(sim.model.jnt_dofadr[target_idx])

def yaw_to_quat(yaw: float) -> np.ndarray:
    """Yaw -> Quaternion (w, x, y, z)"""
    return np.array([np.cos(yaw / 2.0), 0.0, 0.0, np.sin(yaw / 2.0)], dtype=np.float64)

def main():
    # 1. 准备目录
    if os.path.dirname(OUTPUT_FILE):
        os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    print(f"[Info] Initializing Env from: {BDDL_FILE}")
    env = OffScreenRenderEnv(bddl_file_name=BDDL_FILE)
    
    try:
        # 2. 重置环境
        print("[Info] Resetting environment (ignoring BDDL placement)...")
        env.reset()
        sim = env.sim

        # 3. 强制覆盖物体位置
        print("[Info] Overwriting object positions with FIXED_LAYOUT...")
        for obj_name, (tx, ty, tyaw) in FIXED_LAYOUT.items():
            try:
                qpos_adr = find_free_joint_qpos_addr(sim, obj_name)
                qvel_adr = find_free_joint_qvel_addr(sim, obj_name)

                # 设置 XYZ
                # 稍微抬高一点点 (0.82m) 防止嵌入桌子，依靠后面的 Physics Settle 落地
                current_z = sim.data.qpos[qpos_adr + 2]
                target_z = max(current_z, 0.82) 

                sim.data.qpos[qpos_adr]     = tx
                sim.data.qpos[qpos_adr + 1] = ty
                sim.data.qpos[qpos_adr + 2] = target_z

                # 设置旋转
                sim.data.qpos[qpos_adr + 3 : qpos_adr + 7] = yaw_to_quat(tyaw)

                # 清空速度
                sim.data.qvel[qvel_adr : qvel_adr + 6] = 0.0
                
                print(f"  -> Set {obj_name}: Pos=({tx}, {ty}), Yaw={tyaw}")
            except Exception as e:
                print(f"  [Error] Failed to set {obj_name}: {e}")

        # 4. 物理稳定 (Settling)
        # 运行 50 步仿真，让物体在重力作用下自然贴合桌面
        print("[Info] Settling physics (50 steps)...")
        sim.forward()
        
        # 获取正确的 action 维度并创建全0动作
        if hasattr(env, "action_space"):
            act_dim = int(env.action_space.shape[0])
        elif hasattr(env, "env") and hasattr(env.env, "action_space"):
            act_dim = int(env.env.action_space.shape[0])
        else:
            act_dim = 7 # 默认 fallback
            
        zero_action = np.zeros(act_dim, dtype=np.float32)

        for _ in range(50):
            env.step(zero_action)

        # 5. 保存状态
        state_vec = env.get_sim_state() # 获取当前的平坦状态向量
        print(f"[Info] Captured state vector shape: {state_vec.shape}")

        # 复制 50 份，模拟 pruned_init 的格式
        init_states = np.repeat(state_vec[None, :], 50, axis=0)
        
        torch.save(init_states, OUTPUT_FILE)
        print(f"[Success] Saved fixed init states to:\n  {OUTPUT_FILE}")

    finally:
        env.close()

if __name__ == "__main__":
    main()