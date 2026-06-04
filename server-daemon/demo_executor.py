import os
from utils.executor import run_command_in_conda

if __name__ == "__main__":
    cmd = ('nnUNetv2_predict '
           '-i "/root/autodl-tmp/nnUNet_raw/Dataset078_PDAC/imagesTs" '
           '-o "/root/autodl-tmp/nnUNet_outputs" '
           '-d 78 -c 3d_fullres -f 0 '
           '-chk "checkpoint_best.pth"')
    env = "nnunet310"
    workdir = "/root/workspaces/nnUNet-master"

    env_vars = {
        "nnUNet_raw": "/root/autodl-tmp/nnUNet_raw",
        "nnUNet_preprocessed": "/root/autodl-tmp/nnUNet_preprocessed",
        "nnUNet_results": "/root/autodl-tmp/nnUNet_results"
    }
    
    res = run_command_in_conda(cmd, env, workdir, env_vars=env_vars)
    
    if res.returncode == 0:
        print("✅ 成功:")
        print(res.stdout)
    else:
        print("❌ 失败:")
        print(res.stderr)