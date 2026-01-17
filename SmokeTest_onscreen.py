import os
import numpy as np

from libero.libero import benchmark, get_libero_path
from libero.libero.envs.env_wrapper import ControlEnv  # 关键：用 ControlEnv 自己开 renderer

class OnScreenRenderEnv(ControlEnv):
    def __init__(self, **kwargs):
        kwargs["has_renderer"] = True
        kwargs["has_offscreen_renderer"] = False
        kwargs["use_camera_obs"] = False
        # 这个摄像头名不一定必须；你也可以改成 None 允许鼠标拖视角
        kwargs.setdefault("render_camera", None)
        super().__init__(**kwargs)

benchmark_dict = benchmark.get_benchmark_dict()
task_suite_name = "libero_10"
task_suite = benchmark_dict[task_suite_name]()

task_id = 0
task = task_suite.get_task(task_id)
task_bddl_file = os.path.join(
    get_libero_path("bddl_files"),
    task.problem_folder,
    task.bddl_file
)
print("[info]", task.language)
print("[info] bddl:", task_bddl_file)

env_args = {
    "bddl_file_name": task_bddl_file,
}

env = OnScreenRenderEnv(**env_args)
try:
    env.seed(0)
    env.reset()

    init_states = task_suite.get_task_init_states(task_id)
    env.set_init_state(init_states[0])

    for step in range(200):
        # 给一点随机动作，不然画面可能“看起来像没动”
        action = np.zeros(7, dtype=np.float32)
        # action = np.random.uniform(-0.05, 0.05, size=7).astype(np.float32)  # 想看动就用这行替换上面

        obs, reward, done, info = env.step(action)
        env.env.render()   # 关键：窗口刷新
finally:
    env.close()
