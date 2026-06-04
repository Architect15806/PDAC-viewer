from datetime import datetime
import os, logging
from ..constants import LOG_FILE

def setup_logger(log_file=r"log\logger.log", level=logging.INFO):
    """
    配置日志：同时输出到控制台和文件。
    
    参数:
        log_file (str): 日志文件路径。若为 None，则使用默认命名（如 app_20250405.log）
        level: 日志级别，默认 INFO
    """
    # 创建 logger
    logger = logging.getLogger()
    logger.setLevel(level)

    # 避免重复添加 handler（重要！）
    if logger.handlers:
        logger.handlers.clear()

    # 格式化器
    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(filename)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 控制台处理器（StreamHandler）
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件处理器（FileHandler）
    if log_file is None:
        timestamp = datetime.now().strftime("%Y%m%d")
        log_file = f"app_{timestamp}.log"
    
    # 确保日志目录存在
    os.makedirs(os.path.dirname(log_file) if os.path.dirname(log_file) else '.', exist_ok=True)
    
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger

def init_logger():
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    logging.basicConfig(filename=LOG_FILE, filemode='w', level=logging.DEBUG, 
                        format='%(name)s - %(levelname)s - %(message)s')
    
def log_info(message, type="info", log_func=None):
    if type == "info":
        logging.info(message)
        color = "black"
    elif type == "error":
        logging.error(message)
        color = "#FF0000"
    elif type == "debug":
        logging.debug(message)
        color = "#008000"
    elif type == "warning":
        logging.warning(message)
        color = "#FFA500"
    elif type == "critical":
        logging.critical(message)
        color = "#FF0000"
    else:
        return
    
    if log_func is not None:
        log_func(message, color=color)
    