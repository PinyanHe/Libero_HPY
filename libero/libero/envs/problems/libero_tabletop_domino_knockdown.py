import numpy as np

from libero.libero.envs.bddl_base_domain import register_problem
from libero.libero.envs.problems.libero_tabletop_manipulation import (
    Libero_Tabletop_Manipulation,
)


@register_problem
class LIBERO_Tabletop_Domino_Knockdown(Libero_Tabletop_Manipulation):
    """
    Success = (placed red dominoes correctly) AND (push happened after placement)
              AND (all dominoes toppled) for N consecutive steps.
    """

    # ---------- names ----------
    RED = [f"red_domino_{i}" for i in range(1, 7)]
    BLACK = [f"black_domino_{i}" for i in range(1, 5)]
    RED_BODIES = [f"{n}_main" for n in RED]
    BLACK_BODIES = [f"{n}_main" for n in BLACK]
    ALL_BODIES = RED_BODIES + BLACK_BODIES

    # ---------- goal regions (UPDATED to match your latest intended layout) ----------
    # format: (xmin, ymin, xmax, ymax), yaw_range(rad) = (yaw_min, yaw_max)
    GOAL_REGIONS = {
        "red_domino_1": {"xy": ( 0.11,  0.15,  0.19,  0.23), "yaw": (-3.14, 3.14)},
        "red_domino_2": {"xy": (-0.09,  0.04, -0.01,  0.12), "yaw": (-3.14, 3.14)},
        "red_domino_3": {"xy": (-0.21, -0.11, -0.13, -0.03), "yaw": (-3.14, 3.14)},
        "red_domino_4": {"xy": ( 0.12, -0.11,  0.20, -0.03), "yaw": (-3.14, 3.14)},
        "red_domino_5": {"xy": (-0.29, -0.28, -0.21, -0.20), "yaw": (-3.14, 3.14)},
        "red_domino_6": {"xy": (-0.21, -0.51, -0.13, -0.44), "yaw": (-3.14, 3.14)},
    }

    # ---------- thresholds (tune here) ----------
    PLACE_POS_MARGIN = 0.0
    PLACE_YAW_EPS = 0.35
    REQUIRE_UPRIGHT_FOR_PLACE = True
    UPRIGHT_TILT_DEG = 25.0

    PUSH_V_TH = 0.05
    PUSH_W_TH = 1.5
    PUSH_DONT_LISTEN_STEPS = 5

    TOPPLE_TILT_DEG = 60.0
    TOPPLE_RATIO_REQ = 1.0
    LATCH_N = 10

    def reset(self, *args, **kwargs):
        obs = super().reset(*args, **kwargs)
        self._placed_once = False
        self._pushed_once = False
        self._success_latch = 0
        self._placed_step = 0
        self._step_count = 0
        return obs

    def check_success(self):
        return self._check_success()

    # ---------------- helpers ----------------
    @staticmethod
    def _wrap_pi(x: float) -> float:
        return (x + np.pi) % (2 * np.pi) - np.pi

    def _body_pos_yaw(self, body_name: str):
        sim = self.sim
        bid = sim.model.body_name2id(body_name)
        pos = sim.data.body_xpos[bid].copy()
        R = sim.data.body_xmat[bid].reshape(3, 3)
        yaw = float(np.arctan2(R[1, 0], R[0, 0]))
        return pos, yaw

    def _tilt_deg(self, body_name: str) -> float:
        sim = self.sim
        bid = sim.model.body_name2id(body_name)
        R = sim.data.body_xmat[bid].reshape(3, 3)
        z_axis = R[:, 2]
        c = float(abs(z_axis[2]))
        c = max(-1.0, min(1.0, c))
        return float(np.degrees(np.arccos(c)))

    def _in_rect(self, x, y, rect):
        xmin, ymin, xmax, ymax = rect
        m = float(self.PLACE_POS_MARGIN)
        return (xmin - m) <= x <= (xmax + m) and (ymin - m) <= y <= (ymax + m)

    def _yaw_ok(self, yaw, yaw_rng):
        y0, y1 = yaw_rng
        if abs(y0 - y1) < 1e-6:
            return abs(self._wrap_pi(yaw - y0)) <= float(self.PLACE_YAW_EPS)
        return (y0 <= yaw <= y1)

    def _placed_all_red(self) -> bool:
        for name in self.RED:
            body = f"{name}_main"
            pos, yaw = self._body_pos_yaw(body)
            x, y = float(pos[0]), float(pos[1])

            spec = self.GOAL_REGIONS[name]
            if not self._in_rect(x, y, spec["xy"]):
                return False
            if not self._yaw_ok(yaw, spec["yaw"]):
                return False

            if self.REQUIRE_UPRIGHT_FOR_PLACE:
                if self._tilt_deg(body) > float(self.UPRIGHT_TILT_DEG):
                    return False
        return True

    def _motion_triggered_push(self) -> bool:
        sim = self.sim
        if hasattr(sim.data, "body_xvelp") and hasattr(sim.data, "body_xvelr"):
            for b in self.ALL_BODIES:
                bid = sim.model.body_name2id(b)
                v = sim.data.body_xvelp[bid]
                w = sim.data.body_xvelr[bid]
                if float(np.linalg.norm(v)) > float(self.PUSH_V_TH):
                    return True
                if float(np.linalg.norm(w)) > float(self.PUSH_W_TH):
                    return True
        return False

    def _toppled_ratio(self) -> float:
        toppled = 0
        total = len(self.ALL_BODIES)
        for b in self.ALL_BODIES:
            if self._tilt_deg(b) > float(self.TOPPLE_TILT_DEG):
                toppled += 1
        return toppled / float(total)

    # ---------------- main success logic ----------------
    def _check_success(self):
        self._step_count += 1

        # stage 1: placement
        if not self._placed_once:
            if self._placed_all_red():
                self._placed_once = True
                self._placed_step = self._step_count
                self._success_latch = 0
            return False

        # stage 2: push detection
        if self._placed_once and (not self._pushed_once):
            if (self._step_count - self._placed_step) >= int(self.PUSH_DONT_LISTEN_STEPS):
                if self._motion_triggered_push():
                    self._pushed_once = True
                    self._success_latch = 0
            return False

        # stage 3: topple + latch
        ratio = self._toppled_ratio()
        if ratio >= float(self.TOPPLE_RATIO_REQ):
            self._success_latch += 1
        else:
            self._success_latch = 0

        return self._success_latch >= int(self.LATCH_N)
