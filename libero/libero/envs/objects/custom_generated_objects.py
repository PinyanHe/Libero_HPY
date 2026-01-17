"""
Custom generated objects for LIBERO4me:
- LargeRedWoodBlock / LargeBlackWoodBlock: reuse robosuite BoxObject
- OpenTopSortingBox: a simple open-top container with a 'contain_region' site for (In ... box_contain_region)

Put this file at:
  libero/libero/envs/objects/custom_generated_objects.py
"""

from __future__ import annotations

from typing import Tuple, Optional
import xml.etree.ElementTree as ET
import numpy as np

from robosuite.models.objects.primitive import (
    BoxObject,
    CylinderObject,
    BallObject,
    CapsuleObject,
)
from robosuite.models.objects.generated_objects import CompositeObject
from robosuite.models.objects import MujocoXMLObject
import os
# IMPORTANT: adapt this import to match your repo.
# In your repo you already have a register_object decorator used by WhiteStorageBox.
# Usually it's at libero/libero/envs/base_object.py
try:
    from libero.libero.envs.base_object import register_object
except Exception:
    # Some forks install as "libero.envs..."
    from libero.envs.base_object import register_object


# ----------------------------
# Helpers
# ----------------------------

def _ensure_props_and_rotation(obj):
    if not hasattr(obj, "object_properties") or obj.object_properties is None:
        obj.object_properties = {}
    obj.object_properties.setdefault("vis_site_names", {})
    # LIBERO placement initializer expects these attributes for movable objects
    obj.rotation = (0.0, 2 * np.pi)
    obj.rotation_axis = "z"

@register_object
class TangramTriangle(MujocoXMLObject):
    """
    七巧板：三角形积木
    """
    category_name = "tangram_triangle"

    def __init__(
        self,
        name: str = "tangram_triangle",
        fname: str = None, 
        **kwargs,
    ):
        # --- 保持之前的路径查找逻辑不变 ---
        current_dir = os.path.dirname(os.path.abspath(__file__))
        libero_root = os.path.dirname(os.path.dirname(current_dir))
        xml_path = os.path.join(libero_root, "assets", "objects", "tangram_triangle.xml")
        
        if not os.path.exists(xml_path):
            raise FileNotFoundError(f"找不到文件: {xml_path}")

        super().__init__(
            name=name,
            fname=xml_path,
            **kwargs
        )
        _ensure_props_and_rotation(self)
        self.rotation = (0.0, 2 * np.pi) 
        self.rotation_axis = "z"

    # === 【新增】强制覆盖父类的查找逻辑 ===
    def _get_object_subtree(self):
        """
        手动从 XML 树中抓取 root body，绕过父类可能存在的 bug。
        """
        # 1. 尝试找到 worldbody
        worldbody = self.tree.find("worldbody")
        if worldbody is None:
            raise ValueError("TangramTriangle XML 错误: 找不到 <worldbody> 标签！")
        
        # 2. 尝试找到 body
        body = worldbody.find("body")
        if body is None:
            # 备用方案：有时候 xml 解析会把第一个子节点当做 body，即使它不叫 body (极少见)
            # 或者文件里确实没有 body
            bodies = list(worldbody.findall("body"))
            if len(bodies) > 0:
                body = bodies[0]
            else:
                raise ValueError("TangramTriangle XML 错误: <worldbody> 里面是空的！")

        return body
# ----------------------------
# Boxes (2 sizes x 2 colors)
# ----------------------------

@register_object
class LargeRedWoodBlock(BoxObject):
    """
    BDDL type name: large_red_wood_block
    """
    category_name = "large_red_wood_block"

    def __init__(
        self,
        name: str = "large_red_wood_block",
        half_size: Tuple[float, float, float] = (0.03, 0.01, 0.075),
        rgba: Tuple[float, float, float, float] = (0.85, 0.10, 0.10, 1.0),
        density: float = 320.0,
        friction: Tuple[float, float, float] = (1.1, 0.005, 0.0001),
        **kwargs,
    ):
        super().__init__(name=name, size=half_size, rgba=rgba, density=density, friction=friction, **kwargs)
        _ensure_props_and_rotation(self)


@register_object
class SmallRedWoodBlock(BoxObject):
    """
    BDDL type name: small_red_wood_block
    """
    category_name = "small_red_wood_block"

    def __init__(
        self,
        name: str = "small_red_wood_block",
        half_size: Tuple[float, float, float] = (0.022, 0.022, 0.022),  # 4.4cm cube
        rgba: Tuple[float, float, float, float] = (0.85, 0.10, 0.10, 1.0),
        density: float = 320.0,
        friction: Tuple[float, float, float] = (1.1, 0.005, 0.0001),
        **kwargs,
    ):
        super().__init__(name=name, size=half_size, rgba=rgba, density=density, friction=friction, **kwargs)
        _ensure_props_and_rotation(self)


@register_object
class LargeBlackWoodBlock(BoxObject):
    """
    BDDL type name: large_black_wood_block
    """
    category_name = "large_black_wood_block"

    def __init__(
        self,
        name: str = "large_black_wood_block",
        half_size: Tuple[float, float, float] = (0.03, 0.01, 0.075),  # 6cm cube
        rgba: Tuple[float, float, float, float] = (0.10, 0.10, 0.10, 1.0),
        density: float = 320.0,
        friction: Tuple[float, float, float] = (1.1, 0.005, 0.0001),
        **kwargs,
    ):
        super().__init__(name=name, size=half_size, rgba=rgba, density=density, friction=friction, **kwargs)
        _ensure_props_and_rotation(self)


@register_object
class SmallBlackWoodBlock(BoxObject):
    """
    BDDL type name: small_black_wood_block
    """
    category_name = "small_black_wood_block"

    def __init__(
        self,
        name: str = "small_black_wood_block",
        half_size: Tuple[float, float, float] = (0.022, 0.022, 0.022),  # 4.4cm cube
        rgba: Tuple[float, float, float, float] = (0.10, 0.10, 0.10, 1.0),
        density: float = 320.0,
        friction: Tuple[float, float, float] = (1.1, 0.005, 0.0001),
        **kwargs,
    ):
        super().__init__(name=name, size=half_size, rgba=rgba, density=density, friction=friction, **kwargs)
        _ensure_props_and_rotation(self)


# ----------------------------
# Cylinders (2 sizes)
# ----------------------------

@register_object
class RedCylinder(CylinderObject):
    """
    Backward compatible type: red_cylinder
    (kept so your old BDDL won't break)
    """
    category_name = "red_cylinder"

    def __init__(self, name="red_cylinder", **kwargs):
        super().__init__(
            name=name,
            size=(0.022, 0.030),  # (radius, half-height) => dia 4.4cm, height 6cm
            rgba=(0.85, 0.10, 0.10, 1.0),
            density=360.0,
            friction=(1.05, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


@register_object
class RedCylinderBig(CylinderObject):
    category_name = "red_cylinder_big"

    def __init__(self, name="red_cylinder_big", **kwargs):
        super().__init__(
            name=name,
            size=(0.028, 0.035),  # dia 5.6cm, height 7cm
            rgba=(0.85, 0.10, 0.10, 1.0),
            density=360.0,
            friction=(1.05, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


@register_object
class RedCylinderSmall(CylinderObject):
    category_name = "red_cylinder_small"

    def __init__(self, name="red_cylinder_small", **kwargs):
        super().__init__(
            name=name,
            size=(0.022, 0.030),  # dia 4.4cm, height 6cm
            rgba=(0.85, 0.10, 0.10, 1.0),
            density=360.0,
            friction=(1.05, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


# ----------------------------
# Plates (2 sizes)  (BoxObject)
# ----------------------------

@register_object
class RedFlatPlate(BoxObject):
    """
    Backward compatible type: red_flat_plate
    """
    category_name = "red_flat_plate"

    def __init__(self, name="red_flat_plate", **kwargs):
        super().__init__(
            name=name,
            size=(0.050, 0.032, 0.006),  # 10cm x 6.4cm x 1.2cm
            rgba=(0.85, 0.10, 0.10, 1.0),
            density=260.0,
            friction=(1.2, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


@register_object
class RedFlatPlateBig(BoxObject):
    category_name = "red_flat_plate_big"

    def __init__(self, name="red_flat_plate_big", **kwargs):
        super().__init__(
            name=name,
            size=(0.060, 0.040, 0.008),  # 12cm x 8cm x 1.6cm
            rgba=(0.85, 0.10, 0.10, 1.0),
            density=260.0,
            friction=(1.2, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


@register_object
class RedFlatPlateSmall(BoxObject):
    category_name = "red_flat_plate_small"

    def __init__(self, name="red_flat_plate_small", **kwargs):
        super().__init__(
            name=name,
            size=(0.050, 0.032, 0.006),  # 10cm x 6.4cm x 1.2cm
            rgba=(0.85, 0.10, 0.10, 1.0),
            density=260.0,
            friction=(1.2, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


# ----------------------------
# Balls (2 sizes)
# ----------------------------

@register_object
class BlackBall(BallObject):
    """
    Backward compatible type: black_ball
    """
    category_name = "black_ball"

    def __init__(self, name="black_ball", **kwargs):
        super().__init__(
            name=name,
            size=(0.022,),  # radius 2.2cm
            rgba=(0.10, 0.10, 0.10, 1.0),
            density=320.0,
            friction=(1.0, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


@register_object
class BlackBallBig(BallObject):
    category_name = "black_ball_big"

    def __init__(self, name="black_ball_big", **kwargs):
        super().__init__(
            name=name,
            size=(0.028,),  # radius 2.8cm
            rgba=(0.10, 0.10, 0.10, 1.0),
            density=320.0,
            friction=(1.0, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


@register_object
class BlackBallSmall(BallObject):
    category_name = "black_ball_small"

    def __init__(self, name="black_ball_small", **kwargs):
        super().__init__(
            name=name,
            size=(0.022,),  # radius 2.2cm
            rgba=(0.10, 0.10, 0.10, 1.0),
            density=320.0,
            friction=(1.0, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


# ----------------------------
# Capsules (2 sizes)
# ----------------------------

@register_object
class BlackCapsule(CapsuleObject):
    """
    Backward compatible type: black_capsule
    """
    category_name = "black_capsule"

    def __init__(self, name="black_capsule", **kwargs):
        super().__init__(
            name=name,
            size=(0.014, 0.024),  # (radius, half-length) -> total length ~ 7.6cm
            rgba=(0.10, 0.10, 0.10, 1.0),
            density=260.0,
            friction=(1.0, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


@register_object
class BlackCapsuleBig(CapsuleObject):
    category_name = "black_capsule_big"

    def __init__(self, name="black_capsule_big", **kwargs):
        super().__init__(
            name=name,
            size=(0.018, 0.030),  # total length ~ 9.6cm
            rgba=(0.10, 0.10, 0.10, 1.0),
            density=260.0,
            friction=(1.0, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)


@register_object
class BlackCapsuleSmall(CapsuleObject):
    category_name = "black_capsule_small"

    def __init__(self, name="black_capsule_small", **kwargs):
        super().__init__(
            name=name,
            size=(0.014, 0.024),  # total length ~ 7.6cm
            rgba=(0.10, 0.10, 0.10, 1.0),
            density=260.0,
            friction=(1.0, 0.005, 0.0001),
            **kwargs,
        )
        _ensure_props_and_rotation(self)

@register_object
class TangramSquare(BoxObject):
    """
    七巧板：正方形积木
    """
    category_name = "tangram_square"

    def __init__(
        self,
        name: str = "tangram_square",
        # 假设正方形边长 5cm (半长 2.5cm)，厚度 1.5cm (半高 0.75cm)
        half_size: Tuple[float, float, float] = (0.025, 0.025, 0.0075),
        rgba: Tuple[float, float, float, float] = (0.5, 0.8, 0.2, 1.0), # 绿色
        density: float = 300.0,
        friction: Tuple[float, float, float] = (0.5, 0.005, 0.0001),
        **kwargs,
    ):
        super().__init__(name=name, size=half_size, rgba=rgba, density=density, friction=friction, **kwargs)
        _ensure_props_and_rotation(self)

# ----------------------------
# Open-top box container (generated)
# ----------------------------

@register_object
class OpenTopSortingBox(CompositeObject):
    """
    A plain open-top box (no internal partitions), built from 5 box geoms:
    - bottom slab
    - 4 side walls
    plus a 'contain_region' site (type=box) covering the inner cavity.

    BDDL usage:
      (contain_region (:target sorting_box_1))
    then you can use:
      (In ... sorting_box_1_contain_region)

    NOTE:
      Keep site name "contain_region" so LIBERO can auto-generate "<instance>_contain_region".
    """

    category_name = "open_top_sorting_box"

    def __init__(
        self,
        name: str = "open_top_sorting_box",
        # outer half sizes (meters): (0.11,0.11,0.05) => 22cm x 22cm x 10cm
        outer_half_size: Tuple[float, float, float] = (0.14, 0.14, 0.1),
        wall_thickness: float = 0.006,
        floor_thickness: float = 0.006,
        rgba: Tuple[float, float, float, float] = (0.95, 0.95, 0.95, 1.0),
        density: float = 1600.0,
        # Make it "hard to push away" on table
        friction: Tuple[float, float, float] = (25.0, 0.005, 0.0001),
        **kwargs,
    ):
        ox, oy, oz = outer_half_size
        tw = wall_thickness
        tf = floor_thickness

        # Sanity checks
        if tw <= 0 or tf <= 0:
            raise ValueError("wall_thickness and floor_thickness must be positive.")
        if ox <= 2 * tw or oy <= 2 * tw or oz <= tf:
            raise ValueError("Box is too small for the given thickness parameters.")

        # Build 5 geoms: bottom + 4 walls
        geom_types = ["box"] * 5
        geom_names = ["bottom", "wall_x_pos", "wall_x_neg", "wall_y_pos", "wall_y_neg"]

        # Each geom size is half-size
        bottom_size = (ox, oy, tf)
        wall_x_size = (tw, oy, oz - tf)
        wall_y_size = (ox - tw, tw, oz - tf)

        geom_sizes = [bottom_size, wall_x_size, wall_x_size, wall_y_size, wall_y_size]

        # Positions: root at center of outer bounding box
        bottom_pos_z = -oz + tf
        wall_pos_z = tf

        geom_locations = [
            (0.0, 0.0, bottom_pos_z),
            (ox - tw, 0.0, wall_pos_z),
            (-(ox - tw), 0.0, wall_pos_z),
            (0.0, oy - tw, wall_pos_z),
            (0.0, -(oy - tw), wall_pos_z),
        ]

        geom_rgbas = [rgba] * 5

        # Inner cavity (for contain_region)
        inner_hx = ox - 2 * tw
        inner_hy = oy - 2 * tw
        inner_hz = oz - tf

        eps = 0.002
        contain_size = (
            max(inner_hx - eps, 0.001),
            max(inner_hy - eps, 0.001),
            max(inner_hz - eps, 0.001),
        )
        contain_pos = (0.0, 0.0, tf)

        sites = [
            dict(
                name="contain_region",
                type="box",
                pos=contain_pos,
                quat=(1.0, 0.0, 0.0, 0.0),
                size=contain_size,
                rgba=(0.0, 1.0, 0.0, 0.0),
            )
        ]

        super().__init__(
            name=name,
            total_size=(ox, oy, oz),
            geom_types=geom_types,
            geom_sizes=geom_sizes,
            geom_locations=geom_locations,
            geom_names=geom_names,
            geom_rgbas=geom_rgbas,
            rgba=rgba,
            density=density,
            geom_frictions=[friction] * 5,
            sites=sites,
            locations_relative_to_center=True,
            joints="default",
            **kwargs,
        )

        # For placement initializer compatibility
        self.rotation = (0.0, 0.0)
        self.rotation_axis = "z"

        if not hasattr(self, "object_properties") or self.object_properties is None:
            self.object_properties = {}
        self.object_properties.setdefault("vis_site_names", {})

        # ---- Make LIBERO site discovery work (expects obj.worldbody.find("body") ...) ----
        obj = self.get_obj()

        if obj.tag == "mujoco":
            wb = obj.find("worldbody")
            self.worldbody = wb if wb is not None else obj
        elif obj.tag == "body":
            wb = ET.Element("worldbody")
            wb.append(obj)
            self.worldbody = wb
        else:
            self.worldbody = obj

@register_object
class TangramBoard(OpenTopSortingBox):
    """
    七巧板底盘：一个非常浅的盒子
    假设内部空间需要容纳：10cm x 5cm 的拼图区域
    """
    category_name = "tangram_board"

    def __init__(
        self,
        name: str = "tangram_board",
        # 外部尺寸：长 12cm，宽 7cm，高 1.2cm (半高 0.006)
        outer_half_size: Tuple[float, float, float] = (0.06, 0.035, 0.006), 
        wall_thickness: float = 0.005, # 5mm 墙壁
        floor_thickness: float = 0.002, # 2mm 底板
        rgba: Tuple[float, float, float, float] = (0.8, 0.6, 0.4, 1.0), # 木头色
        **kwargs,
    ):
        super().__init__(
            name=name, 
            outer_half_size=outer_half_size, 
            wall_thickness=wall_thickness, 
            floor_thickness=floor_thickness, 
            rgba=rgba, 
            **kwargs
        )
        # 确保它也有 properties
        if not hasattr(self, "object_properties") or self.object_properties is None:
            self.object_properties = {}