import numpy as np
from stl import mesh

def create_tangram_triangle(filename, side_length, thickness):
    """
    创建一个等腰直角三角形
    side_length: 直角边长度 (米)
    thickness: 厚度 (米)
    """
    # 1. 定义顶点
    # 为了让积木重心在中间，我们把中心设为 (0,0,0) 的话计算比较麻烦
    # 这里我们把直角点设为 (0,0,0)，后续在 XML 里调整位置即可
    # 顶点顺序：底面3个，顶面3个
    p0 = [0, 0, 0]
    p1 = [side_length, 0, 0]
    p2 = [0, side_length, 0]
    
    p3 = [0, 0, thickness]
    p4 = [side_length, 0, thickness]
    p5 = [0, side_length, thickness]
    
    vertices = np.array([p0, p1, p2, p3, p4, p5])

    # 2. 定义面 (每个面由两个三角形组成，除了上下底)
    # 必须要逆时针定义点，以确定法线向外
    faces = np.array([
        [0, 2, 1], # 底面
        [3, 4, 5], # 顶面
        [0, 1, 4], [0, 4, 3], # 侧面1 (X轴边)
        [1, 2, 5], [1, 5, 4], # 斜面 (最长边)
        [2, 0, 3], [2, 3, 5]  # 侧面2 (Y轴边)
    ])

    # 3. 创建 Mesh 对象
    triangle_mesh = mesh.Mesh(np.zeros(faces.shape[0], dtype=mesh.Mesh.dtype))
    for i, f in enumerate(faces):
        for j in range(3):
            triangle_mesh.vectors[i][j] = vertices[f[j],:]

    # 4. 保存文件
    triangle_mesh.save(filename)
    print(f"成功生成: {filename}")

# --- 执行生成 ---
# 假设积木尺寸：直角边 5cm，厚度 1.5cm
create_tangram_triangle('tangram_triangle.stl', 0.05, 0.015)