# README
## 整体架构
基本上复用了原LIBERO。
`scripts/`包含各种功能的脚本，有一些用于生成`.pruned_init`文件，有一些用于生成`.stl`文件。
对于运行任务来讲，只需要用到那些用于跑demo的脚本。
`libero/libero/`包含了所有搭建任务的代码，组成架构与原LIBERO完全一致。
## Task 1: 将不同物品放进容积有限的箱子里
### 运行：
直接跑`pack_items_into_box.py`并指定命令行参数即可

  `python scripts/pack_items_into_box.py     --bddl-file libero/libero/bddl_files/my_libero/TABLETOP_SCENE1_pack_items_into_white_storage_box.bddl     --init-file libero/libero/init_files/my_libero/TABLETOP_SCENE1_pack_items_into_white_storage_box.pruned_init      --device keyboard     --directory my_test_data     --num-demonstration 1`

如果有修改bddl file，则需要重新跑一遍`scripts/make_packing_task_init.py`生成最新版的`.pruned_init`文件

## Task 2: domino 多米勒骨牌
### 运行：
直接跑`domino_collection.py`并指定命令行参数即可

  `python scripts/domino_collection.py     --bddl-file libero/libero/bddl_files/libero_domino/LIBERO_Tabletop_Domino_Knockdown.bddl     --device keyboard     --directory my_test_data     --num-demonstration 1`

如果有修改bddl file，则需要重新跑一遍`scripts/make_domino_stack_init.py`生成最新版的`.pruned_init`文件

## Task 3: Tangram
### consist of:
1. 新写了一个资产`tangram_triangle`
   1) `libero/libero/assets/objects/tangram_triangle.xml`
   2) `scripts/make_triangle.py` 跑这个文件会生成这个triangle的stl文件
   3) `libero/libero/assets/meshes/tangram_triangle.stl`
2. 在`libero/libero/envs/objects/custom_generated_objects.py`里加上了TangramTriangle,并改动后复用了之前任务的一些object，形成TangramSquare和TangramBoard
3. bddl文件：`libero/libero/bddl_files/libero_tangram/basic_tangram_puzzle.bddl`
4. `libero/libero/envs/problems/libero_tangram_puzzle_regions.py`
5. 在`libero/libero/benchmark`里做了一些增加：在`__init__.py`里将它注册，在`libero_suite_task_map.py`里增加映射
6. `scripts/collect_tangram_demos.py`里有真正跑demo的代码和简单的完成与否的评分
### 运行：
直接跑`collect_tangram_demos.py`并指定命令行参数即可

  `python scripts/collect_tangram_demos.py     --bddl-file libero/libero/bddl_files/libero_tangram/basic_tangram_puzzle.bddl     --device keyboard     --directory my_test_data     --num-demonstration 1`

如果有更新资产，比如xml文件，则需要首先删除原本的stl文件，然后重新跑一下`make_triangle.py`，最后再将生成的stl文件移动到正确的路径。
  `python scripts/make_triangle.py`
  `cp tangram_triangle.stl libero/libero/assets/meshes/tangram_triangle.stl`
