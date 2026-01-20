# README
## Task 3: Tangram
### consist of:
1. 新写了一个资产tangram_triangle
   1) libero/libero/assets/objects/tangram_triangle.xml
   2) scripts/make_triangle.py 跑这个文件会生成这个triangle的stl文件
   3) libero/libero/assets/meshes/tangram_triangle.stl
2. 在libero/libero/envs/objects/custom_generated_objects.py里加上了TangramTriangle,并改动后复用了之前任务的一些object，形成TangramSquare和TangramBoard
3. bddl文件：libero/libero/bddl_files/libero_tangram/basic_tangram_puzzle.bddl
4. libero/libero/envs/problems/libero_tangram_puzzle_regions.py
5. 在libero/libero/benchmark里做了一些增加，在__init__.py里将它注册，在libero_suite_task_map.py里增加映射
6. scripts/collect_tangram_demos.py里有真正跑demo的代码和简单的完成与否的评分
### 运行：
直接跑`collect_tangram_demos.py`并指定命令行参数即可
`python scripts/collect_tangram_demos.py     --bddl-file libero/libero/bddl_files/libero_tangram/basic_tangram_puzzle.bddl     --device keyboard     --directory my_test_data     --num-demonstration 1`

如果有更新资产，比如xml文件，则需要首先删除原本的stl文件，然后重新跑一下`make_triangle.py`，最后再将生成的stl文件移动到正确的路径。
  `python scripts/make_triangle.py`
  `cp tangram_triangle.stl libero/libero/assets/meshes/tangram_triangle.stl`
