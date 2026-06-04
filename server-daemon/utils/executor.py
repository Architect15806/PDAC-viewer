import subprocess
import os
from .constants import CONDA_PATH

def run_command_in_conda(command, conda_env, work_dir, env_vars=None):
    # 获取当前环境变量
    current_env = os.environ.copy()
    
    # 添加或覆盖临时环境变量
    if env_vars:
        current_env.update(env_vars)
    
    full_cmd = (f"source {CONDA_PATH} && conda activate {conda_env} && cd {work_dir} && {command}")
    
    print(f"Executing: {full_cmd}")
    
    result = subprocess.run(
        ["bash", "-c", full_cmd],
        capture_output=True,
        text=True,
        env=current_env
    )
    
    return result