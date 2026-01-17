import numpy as np
from libero.libero.envs.bddl_base_domain import register_problem
from libero.libero.envs.problems.libero_tabletop_manipulation import (
    Libero_Tabletop_Manipulation,
)

# === 导入注册表和自定义类 ===
from libero.libero.envs.base_object import OBJECTS_DICT
from libero.libero.envs.objects.custom_generated_objects import (
    TangramTriangle,
    TangramSquare,
    TangramBoard
)

# === 手动注入注册表 (保持这个逻辑) ===
print("[DEBUG] 正在手动注入自定义物体到 OBJECTS_DICT...")
OBJECTS_DICT["tangram_triangle"] = TangramTriangle
OBJECTS_DICT["tangram_square"] = TangramSquare
OBJECTS_DICT["tangram_board"] = TangramBoard
# ==============================

@register_problem
class LIBERO_Tangram_Puzzle(Libero_Tabletop_Manipulation):
    """
    Goal: Place the square and two triangles into the board frame.
    """
    PIECES = ["block_sq", "block_tri1", "block_tri2"]
    BOARD = "puzzle_board"
    STACKING_THRESHOLD = 0.025 

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.piece_bodies = [f"{name}_main" for name in self.PIECES]
        self.board_body = f"{self.BOARD}_main"

    # === 【新增必杀技】重写物体加载逻辑，接管实例化 ===
    def _load_objects_in_arena(self, mujoco_arena):
        print("\n[DEBUG] --- 进入自定义 _load_objects_in_arena ---")
        
        # 1. 获取 BDDL 解析出的物体列表
        # 结构通常是: {'tangram_triangle': ['block_tri1', 'block_tri2'], ...}
        objects_by_category = self.parsed_problem["objects"]
        print(f"[DEBUG] BDDL 需要加载的物体: {objects_by_category}")

        # 2. 遍历并手动实例化
        for category, obj_names in objects_by_category.items():
            # 跳过不需要处理的类型（如果有的话）
            if category not in OBJECTS_DICT:
                print(f"[DEBUG] ❌ 警告: 类型 '{category}' 未在 OBJECTS_DICT 中找到，无法实例化！")
                continue

            ObjClass = OBJECTS_DICT[category]
            
            for obj_name in obj_names:
                print(f"[DEBUG]   -> 正在实例化 {obj_name} (类: {ObjClass.__name__})")
                try:
                    # 创建对象实例
                    obj_instance = ObjClass(name=obj_name)
                    
                    # 【关键】将实例加入到 self.objects_dict
                    # 这就是之前 KeyError 报错缺少的一步
                    self.objects_dict[obj_name] = obj_instance
                    
                    print(f"[DEBUG]   ✅ {obj_name} 已加入 objects_dict")
                except Exception as e:
                    print(f"[DEBUG]   ❌ {obj_name} 实例化失败: {e}")
                    raise e
        
        print("[DEBUG] --- 物体加载完成 ---\n")

    def check_success(self):
        # 1. 获取底板的位置
        try:
            board_pos, _ = self._body_pos_yaw(self.board_body)
        except Exception:
            return False
        
        # 扩大一点范围容差
        board_x_min = board_pos[0] - 0.08
        board_x_max = board_pos[0] + 0.08
        board_y_min = board_pos[1] - 0.05
        board_y_max = board_pos[1] + 0.05
        
        board_surface_z = board_pos[2]

        for piece_name in self.piece_bodies:
            try:
                pos, _ = self._body_pos_yaw(piece_name)
            except Exception:
                return False

            # Check XY
            if not (board_x_min < pos[0] < board_x_max and 
                    board_y_min < pos[1] < board_y_max):
                return False 
            
            # Check Z
            relative_z = pos[2] - board_surface_z
            if relative_z > self.STACKING_THRESHOLD:
                return False

        return True

    def _body_pos_yaw(self, body_name: str):
        sim = self.sim
        try:
            bid = sim.model.body_name2id(body_name)
        except ValueError:
            bid = sim.model.body_name2id(body_name.replace("_main", ""))
            
        pos = sim.data.body_xpos[bid].copy()
        R = sim.data.body_xmat[bid].reshape(3, 3)
        yaw = float(np.arctan2(R[1, 0], R[0, 0]))
        return pos, yaw