import os

# robosuite 常用基类
try:
    from robosuite.models.objects import MujocoXMLObject
    from robosuite.utils.mjcf_utils import xml_path_completion
except Exception as e:
    raise ImportError(
        "Cannot import robosuite MujocoXMLObject. "
        "Make sure robosuite is installed and importable inside your libero env."
    ) from e


_ASSET_REL = os.path.join("objects", "cap_unscrewing")
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
# libero/libero/envs/objects/  -> libero/libero/assets/
_ASSET_ROOT = os.path.normpath(os.path.join(_THIS_DIR, "..", "..", "assets", _ASSET_REL))


def _asset_xml(name: str) -> str:
    path = os.path.join(_ASSET_ROOT, name)
    # xml_path_completion 在 robosuite 里会做一些路径兼容处理；如果不需要也能直接 return path
    return xml_path_completion(path)


class BottleBodyObject(MujocoXMLObject):
    """
    Bottle body (usually you will FIX it in the scene as a fixture).
    Important sites:
      - mouth_site: bottle mouth center
      - body_site: a generic reference point
    """
    def __init__(self, name="bottle_body"):
        super().__init__(
            fname=_asset_xml("bottle_body.xml"),
            name=name,
            joints=None,             # 瓶身通常在场景里被固定；如果你需要它可移动，改成 "free"
            obj_type="all",
            duplicate_collision_geoms=True,
        )

    @property
    def important_sites(self):
        return {
            "mouth": "mouth_site",
            "body": "body_site",
        }


class BottleCapObject(MujocoXMLObject):
    """
    Bottle cap as a free object.
    Important sites:
      - grasp_site: for gripper alignment
      - bottom_site: for aligning to bottle mouth
    """
    def __init__(self, name="bottle_cap"):
        super().__init__(
            fname=_asset_xml("bottle_cap.xml"),
            name=name,
            joints=None,             # xml 内已经有 free joint；这里保持 None
            obj_type="all",
            duplicate_collision_geoms=True,
        )

    @property
    def important_sites(self):
        return {
            "grasp": "grasp_site",
            "bottom": "bottom_site",
        }
