import sys
import os

print("正在检查 libero.libero.envs.base_object 的内容...")

try:
    # 尝试导入 base_object 模块
    import libero.libero.envs.base_object as base_obj
    
    print(f"成功导入模块: {base_obj}")
    print("模块内的属性有:")
    
    # 打印所有大写变量（通常是全局常量/字典）
    candidates = [attr for attr in dir(base_obj) if not attr.startswith("__")]
    print(candidates)
    
    print("\n正在寻找字典类型的变量...")
    for attr in candidates:
        val = getattr(base_obj, attr)
        if isinstance(val, dict):
            print(f" -> 找到字典: {attr} (包含 {len(val)} 个元素)")
            # 打印前几个key看看像不像物体名
            keys = list(val.keys())[:5]
            print(f"    Keys: {keys}")

except ImportError as e:
    print(f"导入失败: {e}")
    # 尝试读取文件内容看看
    try:
        path = "libero/libero/envs/base_object.py"
        print(f"\n尝试直接读取文件: {path}")
        with open(path, "r") as f:
            lines = f.readlines()
            for line in lines:
                if "register_object" in line or "=" in line:
                    print(f"Line: {line.strip()}")
    except Exception as ex:
        print(f"读取文件失败: {ex}")