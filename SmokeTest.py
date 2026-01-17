from libero.libero.benchmark import get_benchmark_dict, get_benchmark

# 1. 打印所有可用 benchmark
print("Available Benchmarks:", get_benchmark_dict().keys())

# 2. 尝试加载你的 benchmark
try:
    benchmark = get_benchmark("libero_tangram")(task_order_index=0)
    print(f"Successfully loaded: {benchmark.name}")
    print(f"Tasks in this benchmark: {benchmark.get_task_names()}")
    
    # 3. 检查 BDDL 路径是否解析正确
    print(f"BDDL Path for task 0: {benchmark.get_task_bddl_file_path(0)}")
except Exception as e:
    print(f"Error loading benchmark: {e}")