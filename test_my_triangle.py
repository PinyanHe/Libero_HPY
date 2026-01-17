import numpy as np
import robosuite as suite
from robosuite.models import MujocoWorldBase
import xml.etree.ElementTree as ET

# 导入你的类
try:
    from libero.libero.envs.objects.custom_generated_objects import TangramTriangle
    print("成功导入 TangramTriangle 类！")
except ImportError as e:
    print("导入失败:", e)
    exit()

def test_visualize():
    print("正在初始化 MuJoCo 世界...")
    world = MujocoWorldBase()

    print("正在实例化 TangramTriangle...")
    triangle_obj = TangramTriangle(name="test_triangle")
    
    print("正在设置初始位置...")
    obj_element = triangle_obj.get_obj()
    # 把它举高 (z=0.3)，稍微偏一点 (x=0.05)
    obj_element.set("pos", "0.05 0 0.3") 
    
    print("正在合并到世界...")
    world.merge(triangle_obj)
    
    # --- 【修改处】 ---
    # 1. 删除了报错的 new_joint 代码
    # 2. 增加一个简单的地面，接住掉下来的积木
    ground = ET.Element("geom", attrib={
        "name": "ground", 
        "type": "plane", 
        "pos": "0 0 0", 
        "size": "2 2 0.1", 
        "rgba": "0.5 0.5 0.5 1"
    })
    world.worldbody.append(ground)
    # ----------------
    
    print("正在启动渲染器...")
    model = world.get_model(mode="mujoco")
    
    import mujoco
    import mujoco_viewer

    mj_model = mujoco.MjModel.from_xml_string(model)
    mj_data = mujoco.MjData(mj_model)
    
    viewer = mujoco_viewer.MujocoViewer(mj_model, mj_data)
    
    print("\n=== 🎉 成功！你应该能看到青色的三角形掉在灰色地板上！=== \n")

    # 循环渲染
    for _ in range(5000):
        mujoco.mj_step(mj_model, mj_data)
        viewer.render()
        if not viewer.is_alive:
            break

if __name__ == "__main__":
    test_visualize()