import os
from PyQt6.QtCore import Qt

# 日志配置
LOG_FILE = "log\history.log"


# UI 配置

## 常数
UI_MAX_LOG_LINES = 200

## 地址
APP_ROOT_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
DEFAULT_IMAGE_DIR = r"D:\Warkspaces\Datasets\nnUNet_raw\Dataset078_PDAC\imagesTr"
DEFAULT_LABEL_DIR = r"D:\Warkspaces\Datasets\nnUNet_raw\Dataset078_PDAC\labelsTr"
DEFAULT_OUTPUT_DIR = os.path.join(APP_ROOT_DIR, r"Mandeville")
COLOR_MAPPER_JSON_PATH = os.path.join(APP_ROOT_DIR, r"resources\color_mapper.json")
CACHE_ROOT = os.path.join(APP_ROOT_DIR, r"cache")

## 风格
UI_AXIS_LINE_COLOR = Qt.GlobalColor.blue
UI_AXIS_LINE_WIDTH = 1
UI_AXIS_LINE_STYLE = Qt.PenStyle.DashLine

# Qt.GlobalColor.red - 红色
# Qt.GlobalColor.green - 绿色
# Qt.GlobalColor.blue - 蓝色
# Qt.GlobalColor.yellow - 黄色
# Qt.GlobalColor.cyan - 青色
# Qt.GlobalColor.magenta - 洋红色
# Qt.GlobalColor.white - 白色
# Qt.GlobalColor.black - 黑色
# Qt.GlobalColor.gray - 灰色
# Qt.PenStyle.SolidLine - 实线（默认）
# Qt.PenStyle.DashLine - 虚线
# Qt.PenStyle.DotLine - 点线
# Qt.PenStyle.DashDotLine - 点划线
# Qt.PenStyle.DashDotDotLine - 双点划线

UI_DEFAULT_OPACITY = 0.3

# UI_SEG_COLOR_MAP = {
#     1: [255, 0, 0],      # 红色
#     2: [0, 255, 0],      # 绿色
#     3: [0, 0, 255],      # 蓝色
#     4: [255, 165, 0],    # 橙色
#     5: [0, 255, 255],    # 青色
#     6: [128, 0, 128]     # 紫色
# }

## 在线推理
# OL_HOST = "connect.bjb2.seetacloud.com"
# OL_PORT=11956
# OL_USERNAME="root"
# OL_PASSWORD="14rWMVlS93jU"
# OL_MANDEVILLE = r"/root/autodl-tmp/Mandeville"

OL_HOST = "ssh.cn-zhongwei-1.paracloud.com"
OL_PORT = 22
OL_USERNAME = "scxi925@BSCC-N56R5"
OL_PASSWORD = "Vx73755375"
OL_MANDEVILLE = r"/data/home/scxi925/run/zty/warkspaces/server-daemon/Mandeville"
OL_CONDA_PATH = r"/data/home/scxi925/run/envaronments/etc/profile.d/conda.sh"
OL_CONDA_ENV_NAME = "nnunet310"
OL_SERVER_DIR = r"/data/home/scxi925/run/zty/warkspaces/server-daemon"

LC_MANDEVILLE = r"D:\Warkspaces\Coding\PDAC_software\Mandeville"
TIMEOUT, INTERVAL = 30, 1

## CT 图像内容
CT_ObJ_MAP = {
    0: "背景",
    1: "动脉",
    2: "肿瘤",
    3: "静脉",
    4: "胰腺",
}
CT_ART_ID, CT_TUM_ID, CT_VEN_ID, CT_PANCREAS_ID = 1, 2, 3, 4