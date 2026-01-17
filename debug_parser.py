import xml.etree.ElementTree as ET
import os

# 你的 XML 绝对路径
xml_path = "/home/pinyann/LIBERO/libero/libero/assets/objects/tangram_triangle.xml"

print(f"--- 正在诊断文件: {xml_path} ---")

if not os.path.exists(xml_path):
    print("❌ 致命错误：文件不存在！")
    exit()

try:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    print(f"1. 根节点: <{root.tag}>")
    
    wb = root.find("worldbody")
    if wb is None:
        print("❌ 错误：找不到 <worldbody>。")
        # 尝试打印所有子节点看看有什么
        print(f"   根节点下的子节点: {[child.tag for child in root]}")
    else:
        print(f"2. 找到 <worldbody>。")
        
        # 这是 Robosuite 报错的那一步：查找直接子节点 body
        body = wb.find("body")
        
        if body is None:
            print("❌❌❌ 致命错误：在 <worldbody> 下找不到 <body>！")
            print("   <worldbody> 里的内容实际上是：")
            for child in wb:
                print(f"   - <{child.tag}> (属性: {child.attrib})")
        else:
            print(f"✅ 成功找到 <body>: {body}")
            print("   如果是这样，Robosuite 不应该报错。")

except Exception as e:
    print(f"❌ 解析异常: {e}")