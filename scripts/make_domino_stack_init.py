import os
import numpy as np
import torch
from libero.libero.envs import OffScreenRenderEnv

BDDL = "libero/libero/bddl_files/libero_domino/LIBERO_Tabletop_Domino_Knockdown.bddl"
OUT  = "libero/libero/init_files/libero_domino/LIBERO_Tabletop_Domino_Knockdown.pruned_init"

RED = [f"red_domino_{i}" for i in range(1, 7)]

# 你的 half_size（现在红 domino 不再堆叠了，这些值不再参与摆放，但保留以尽量少改动）
HALF_X, HALF_Y, HALF_Z = 0.010, 0.004, 0.040

def find_free_joint_qpos_addr(sim, obj_name: str) -> int:
    hits = []
    for j in range(sim.model.njnt):
        jname = sim.model.joint(j).name
        if jname and obj_name in jname:
            adr = int(sim.model.jnt_qposadr[j])
            jtype = int(sim.model.jnt_type[j])
            hits.append((jname, adr, jtype))
    if not hits:
        raise RuntimeError(f"Cannot find joint name containing '{obj_name}'")
    for (jn, adr, jt) in hits:
        if jt == 0:  # free joint
            return adr
    return hits[0][1]

def find_free_joint_qvel_addr(sim, obj_name: str) -> int:
    # free joint 有 6 维 qvel
    hits = []
    for j in range(sim.model.njnt):
        jname = sim.model.joint(j).name
        if jname and obj_name in jname:
            dof_adr = int(sim.model.jnt_dofadr[j])
            jtype = int(sim.model.jnt_type[j])
            hits.append((jname, dof_adr, jtype))
    if not hits:
        raise RuntimeError(f"Cannot find joint name containing '{obj_name}'")
    for (jn, adr, jt) in hits:
        if jt == 0:
            return adr
    return hits[0][1]

def yaw_to_quat(yaw: float) -> np.ndarray:
    # mujoco free joint quat: (w, x, y, z)
    return np.array([np.cos(yaw / 2.0), 0.0, 0.0, np.sin(yaw / 2.0)], dtype=np.float64)

def quat_mul(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    # (w,x,y,z) Hamilton product: q = q1 ⊗ q2
    w1, x1, y1, z1 = [float(v) for v in q1]
    w2, x2, y2, z2 = [float(v) for v in q2]
    return np.array([
        w1*w2 - x1*x2 - y1*y2 - z1*z2,
        w1*x2 + x1*w2 + y1*z2 - z1*y2,
        w1*y2 - x1*z2 + y1*w2 + z1*x2,
        w1*z2 + x1*y2 - y1*x2 + z1*w2
    ], dtype=np.float64)

def quat_to_yaw(q: np.ndarray) -> float:
    # q = (w, x, y, z), 提取绕 world z 的 yaw（假设接近竖直，不需要roll/pitch）
    w, x, y, z = [float(v) for v in q]
    return float(np.arctan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z)))

def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)

    env = OffScreenRenderEnv(bddl_file_name=BDDL)
    try:
        env.reset()
        sim = env.sim

        # --------- 红 domino：复用 BDDL/reset 的位置；立正 + 强制 yaw=1.5705 ----------
        for obj in RED:
            adr = find_free_joint_qpos_addr(sim, obj)

            # 位置完全复用 reset 采样出的 xyz（不动）
            # xyz = sim.data.qpos[adr:adr+3]  # 仅说明：我们不改它

            # 立正：直接写一个“纯 yaw”的四元数 => 自动去掉 roll/pitch
            sim.data.qpos[adr+3:adr+7] = yaw_to_quat(1.5705)

            # 清零速度，避免 reset 时带一点角速度导致歪/倒
            vadr = find_free_joint_qvel_addr(sim, obj)
            sim.data.qvel[vadr:vadr+6] = 0.0

        # --------- 黑 domino：保持你原来的逻辑不变 ----------
        BLACK = [f"black_domino_{i}" for i in range(1, 5)]
        BLACK_YAW = {
            "black_domino_1": 0.0,
            "black_domino_2": 0.0,
            "black_domino_3": np.pi / 2,
            "black_domino_4": 0.0,
        }

        for obj in BLACK:
            adr = find_free_joint_qpos_addr(sim, obj)

            # 不改 xyz：保持 reset 采样出来的
            yaw = float(BLACK_YAW[obj])
            sim.data.qpos[adr+3:adr+7] = yaw_to_quat(yaw)  # 竖直 + 指定yaw

            vadr = find_free_joint_qvel_addr(sim, obj)
            sim.data.qvel[vadr:vadr+6] = 0.0

        sim.forward()

        # --------- settle 几步，让接触稳定 ----------
        if hasattr(env, "action_space"):
            act_dim = int(env.action_space.shape[0])
        elif hasattr(env, "env") and hasattr(env.env, "action_space"):
            act_dim = int(env.env.action_space.shape[0])
        else:
            act_dim = 7

        zero = np.zeros(act_dim, dtype=np.float32)
        for _ in range(5):
            env.step(zero)

        state_vec = env.get_sim_state()
        print("state_vec:", type(state_vec), state_vec.shape, state_vec.dtype)

        init_states = np.repeat(state_vec[None, :], 50, axis=0)
        torch.save(init_states, OUT)
        print("Saved:", OUT, "shape:", init_states.shape)

    finally:
        env.close()

if __name__ == "__main__":
    main()
