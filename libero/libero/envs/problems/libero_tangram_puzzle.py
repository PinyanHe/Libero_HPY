import numpy as np
from libero.libero.envs.bddl_base_domain import register_problem
from libero.libero.envs.problems.libero_tabletop_manipulation import (
    Libero_Tabletop_Manipulation,
)

from libero.libero.envs.base_object import OBJECTS_DICT
from libero.libero.envs.objects.custom_generated_objects import (
    TangramTriangle,
    TangramSquare,
    TangramBoard,
)

print("[DEBUG] 正在手动注入自定义物体到 OBJECTS_DICT...")
OBJECTS_DICT["tangram_triangle"] = TangramTriangle
OBJECTS_DICT["tangram_square"] = TangramSquare
OBJECTS_DICT["tangram_board"] = TangramBoard


@register_problem
class LIBERO_Tangram_Puzzle(Libero_Tabletop_Manipulation):
    """
    Goal: Place the square and two triangles flat into the board frame.
    """

    PIECES = ["block_sq", "block_tri1", "block_tri2"]
    BOARD = "puzzle_board"
    STACKING_THRESHOLD = 0.025

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.piece_bodies = [f"{name}_main" for name in self.PIECES]
        # ✅ 你 log 里真实名字是 puzzle_board_root
        self.board_body = f"{self.BOARD}_root"

    def _load_objects_in_arena(self, mujoco_arena):
        print("\n[DEBUG] --- 进入自定义 _load_objects_in_arena ---")
        objects_by_category = self.parsed_problem["objects"]
        print(f"[DEBUG] BDDL 需要加载的物体: {objects_by_category}")

        for category, obj_names in objects_by_category.items():
            if category not in OBJECTS_DICT:
                print(f"[DEBUG] ❌ 警告: 类型 '{category}' 未在 OBJECTS_DICT 中找到")
                continue
            ObjClass = OBJECTS_DICT[category]
            for obj_name in obj_names:
                print(f"[DEBUG]   -> 正在实例化 {obj_name} (类: {ObjClass.__name__})")
                obj_instance = ObjClass(name=obj_name)
                self.objects_dict[obj_name] = obj_instance
                print(f"[DEBUG]   ✅ {obj_name} 已加入 objects_dict")

        print("[DEBUG] --- 物体加载完成 ---\n")

    def check_success(self):
        try:
            board_pos, _ = self._body_pos_yaw(self.board_body)
        except Exception:
            return False

        board_x_min = board_pos[0] - 0.08
        board_x_max = board_pos[0] + 0.08
        board_y_min = board_pos[1] - 0.05
        board_y_max = board_pos[1] + 0.05
        board_surface_z = board_pos[2]

        for piece_body in self.piece_bodies:
            try:
                pos, _ = self._body_pos_yaw(piece_body)
            except Exception:
                return False

            if not (board_x_min < pos[0] < board_x_max and board_y_min < pos[1] < board_y_max):
                return False

            if (pos[2] - board_surface_z) > self.STACKING_THRESHOLD:
                return False

        return True

    def _body_pos_yaw(self, body_name: str):
        sim = self.sim
        # 兜底：_main / _root 都试一下
        candidates = [body_name]
        if body_name.endswith("_main"):
            candidates.append(body_name.replace("_main", "_root"))
            candidates.append(body_name.replace("_main", ""))
        if body_name.endswith("_root"):
            candidates.append(body_name.replace("_root", "_main"))
            candidates.append(body_name.replace("_root", ""))

        bid = None
        for n in candidates:
            try:
                bid = sim.model.body_name2id(n)
                break
            except Exception:
                continue
        if bid is None:
            raise ValueError(f"body not found: {body_name} (tried {candidates})")

        pos = sim.data.body_xpos[bid].copy()
        R = sim.data.body_xmat[bid].reshape(3, 3)
        yaw = float(np.arctan2(R[1, 0], R[0, 0]))
        return pos, yaw
