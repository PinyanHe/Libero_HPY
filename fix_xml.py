# 严格模仿 bbq_sauce 的双层结构
xml_content = """<mujoco model="tangram_triangle">
  <asset>
    <mesh name="triangle_mesh" file="../meshes/tangram_triangle.stl" scale="1 1 1"/>
  </asset>
  <worldbody>
    <body>
      <body name="object">
        <geom name="g0" type="mesh" mesh="triangle_mesh" 
              rgba="0.2 0.8 0.8 1" 
              density="600"
              friction="0.5 0.005 0.0001"
              solimp="0.998 0.998 0.001" solref="0.001 1"
        />
        <!-- 核心 Sites (用于定位) -->
        <site name="bottom_site" pos="0 0 0" size="0.002" rgba="0 0 0 0"/>
        <site name="top_site" pos="0 0 0.015" size="0.002" rgba="0 0 0 0"/>
        <site name="horizontal_radius_site" pos="0.05 0 0" size="0.002" rgba="0 0 0 0"/>
        
        <!-- 你的抓取点 -->
        <site name="default_site" pos="0.015 0.015 0.0075" size="0.002" rgba="1 0 0 0"/>
      </body>
      
      <!-- 外层 Body 的 Sites (保持 bbq_sauce 的风格，虽然这里其实可以用不到，但为了防报错加上) -->
      <site name="bottom_site_wrapper" pos="0 0 0" size="0.001" rgba="0 0 0 0"/> 
    </body>
  </worldbody>
</mujoco>"""