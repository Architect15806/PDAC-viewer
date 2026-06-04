import os

# CONDA_PATH = r"/root/miniconda3/etc/profile.d/conda.sh"
CONDA_PATH = r"/data/home/scxi925/run/envaronments/etc/profile.d/conda.sh"

MANDEVILLE = r"/data/home/scxi925/run/zty/warkspaces/server-daemon/Mandeville"

MQ_CACHE_DIR = os.path.join(MANDEVILLE, r"temp")
MQ_CACHE_FILE = os.path.join(MANDEVILLE, r"temp/socket.tmp")
MQ_IPC_ADDR = f"ipc://{MQ_CACHE_FILE}"

UNDONE_DIR = os.path.join(MANDEVILLE, r"undone")
WORKSPACE_DIR = os.path.join(MANDEVILLE, r"workspace")
DONE_DIR = os.path.join(MANDEVILLE, r"done")
LOG_DIR = os.path.join(MANDEVILLE, r"log")

NNUNET_ENV_NAME = "nnunet310"
NNUNET_DATA_DIR="/data/home/scxi925/run/zty/dotasets/nnUNet"
NNUNET_WORK_DIR = r"/data/home/scxi925/run/zty/warkspaces/nnUNet-master"
NNUNET_ENV_VARS = {
    "nnUNet_raw": os.path.join(NNUNET_DATA_DIR, r"nnUNet_raw"),
    "nnUNet_preprocessed": os.path.join(NNUNET_DATA_DIR, r"nnUNet_preprocessed"),
    "nnUNet_results": os.path.join(NNUNET_DATA_DIR, r"nnUNet_results")
}


