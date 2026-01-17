from libero.libero.envs.bddl_base_domain import register_problem
from libero.libero.envs.problems.libero_tabletop_manipulation import Libero_Tabletop_Manipulation


@register_problem
class LIBERO_Tabletop_Pack_Items_Into_White_Storage_Box(Libero_Tabletop_Manipulation):
    pass
