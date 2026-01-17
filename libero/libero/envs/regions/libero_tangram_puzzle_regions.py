import numpy as np

def get_libero_tangram_puzzle_regions():
    """
    定义 LIBERO_Tangram_Puzzle 任务的初始化区域。
    格式： "region_name": [(x_min, x_max), (y_min, y_max)]
    注意：名字必须和 BDDL 文件里的 region name 完全一致。
    """
    regions = {
        # 1. 正方形积木初始区 (对应 BDDL: -0.20 -0.20 -0.10 -0.10)
        "block_sq_init_region": [(-0.20, -0.10), (-0.20, -0.10)],
        
        # 2. 三角形1初始区 (对应 BDDL: -0.20 -0.35 -0.10 -0.25)
        "block_tri1_init_region": [(-0.20, -0.10), (-0.35, -0.25)],
        
        # 3. 三角形2初始区 (对应 BDDL: -0.20 -0.05 -0.10 0.05)
        "block_tri2_init_region": [(-0.20, -0.10), (-0.05, 0.05)],
        
        # 4. 底板初始区 (对应 BDDL: 0.05 -0.10 0.15 0.10)
        "board_init_region": [(0.05, 0.15), (-0.10, 0.10)],
    }
    return regions