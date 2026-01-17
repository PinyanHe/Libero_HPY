import os
import xml.etree.ElementTree as ET

# 你任务中用到的所有物品名称关键词
target_keywords = [
    "milk", "yellow_book", "bbq_sauce", "cream_cheese", 
    "white_bowl", "plate", "red_coffee_mug", "wine_bottle", 
    "basket", "sorting_box"
]

print(f"{'OBJECT (File)':<30} {'SHAPE':<10} {'XML SIZE PARAM':<20} {'ACTUAL DIMENSIONS (Meter)'}")
print("-" * 100)

# 递归搜索当前目录下的 .xml 文件
found_files = {}
for root, dirs, files in os.walk("."):
    for file in files:
        if file.endswith(".xml"):
            path = os.path.join(root, file)
            # 检查这个文件是否是我们想要找的物品
            for keyword in target_keywords:
                if keyword in file and "collision" not in file: # 排除纯碰撞文件，找主文件
                    # 简单的去重逻辑，保留路径最短的（通常是源文件）
                    if keyword not in found_files or len(path) < len(found_files[keyword]):
                        found_files[keyword] = path

# 解析并打印信息
for keyword in target_keywords:
    if keyword not in found_files:
        print(f"{keyword:<30} [Not Found in this directory]")
        continue
    
    path = found_files[keyword]
    filename = os.path.basename(path)
    
    try:
        tree = ET.parse(path)
        root_xml = tree.getroot()
        
        # 寻找带有 size 属性的几何体 (geom)
        # 通常 collision geom 定义了物理大小
        geoms = root_xml.findall(".//geom[@size]")
        
        # 简单的启发式：取第一个定义的有意义的几何体
        target_geom = None
        for g in geoms:
            if g.get('group') != '1': # group 1 通常是 visual (视觉)，0 或默认是 collision (碰撞)
                target_geom = g
                break
        if target_geom is None and geoms: target_geom = geoms[0]

        if target_geom is not None:
            g_type = target_geom.get('type', 'sphere') # 默认为球体
            g_size = target_geom.get('size')
            vals = [float(x) for x in g_size.split()]
            
            dim_str = ""
            if g_type == "box":
                # MuJoCo Box size 是半长 (half-extents)
                # 实际长宽高 = size * 2
                l, w, h = vals[0]*2, vals[1]*2, vals[2]*2
                dim_str = f"{l:.3f} x {w:.3f} x {h:.3f} (LxWxH)"
            elif g_type == "cylinder":
                # Cylinder size 是 "半径 高度(半高)"
                r, h = vals[0], vals[1]*2
                dim_str = f"Rad:{r:.3f} Height:{h:.3f}"
            elif g_type == "sphere":
                r = vals[0]
                dim_str = f"Rad:{r:.3f}"
            else:
                dim_str = f"Raw: {g_size}"
            
            print(f"{filename:<30} {g_type:<10} {g_size:<20} {dim_str}")
        
        else:
            # 检查是否是 Mesh (网格)
            mesh_geom = root_xml.find(".//geom[@type='mesh']")
            if mesh_geom is not None:
                mesh_name = mesh_geom.get('mesh')
                # 尝试找 asset 下的 scale
                asset_mesh = root_xml.find(f".//asset/mesh[@name='{mesh_name}']")
                scale = asset_mesh.get('scale', '1 1 1') if asset_mesh is not None else "1 1 1"
                print(f"{filename:<30} MESH       Scale: {scale:<13} (Size defined by STL file)")
            else:
                print(f"{filename:<30} ?          No geom size found")

    except Exception as e:
        print(f"{filename:<30} Error parsing: {e}")