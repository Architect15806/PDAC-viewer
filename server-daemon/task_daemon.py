#!/usr/bin/env python3
import os, sys, time, json, shutil, logging
import zmq

from datetime import datetime
from task_planner import get_time_stamp
from utils.executor import run_command_in_conda
from utils.constants import (MQ_CACHE_DIR, MQ_CACHE_FILE, MQ_IPC_ADDR, 
                             NNUNET_ENV_NAME, NNUNET_ENV_VARS, NNUNET_WORK_DIR,
                             UNDONE_DIR, WORKSPACE_DIR, DONE_DIR, LOG_DIR)

class Daemon:

    def __init__(self):
        self.clear_cache()
        log_filename = os.path.join(LOG_DIR, f"app_{get_time_stamp()}.log")
        self.setup_logger(log_file=log_filename, level=logging.DEBUG)

        context = zmq.Context()
        socket = context.socket(zmq.PULL)
        socket.bind(MQ_IPC_ADDR)
        
        logging.info("daemon: >>>=== 进程守护者 Daemon 启动成功 ===<<<")
        try:
            while True:
                # Step 1: 阻塞接收消息
                msg = socket.recv_string()
                logging.info(f"daemon: 进程守护者 Daemon 收到: {msg}")
                try:
                    task_data = json.loads(msg)
                except Exception as e:
                    logging.error(f"daemon: 未知 JSON 解析错误（Step 1）：{e}")
                    continue
                
                # Step 2: 构建 workspace 目录
                self.clear_folder(WORKSPACE_DIR)
                try:
                    shutil.move(os.path.join(UNDONE_DIR, task_data["art_name"]), 
                                os.path.join(WORKSPACE_DIR, "PDAC_00_0000.nii.gz"))
                    shutil.move(os.path.join(UNDONE_DIR, task_data["ven_name"]), 
                                os.path.join(WORKSPACE_DIR, "PDAC_00_0001.nii.gz"))
                except Exception as e:
                    logging.error(f"daemon: 未知文件复制错误（Step 2）：{e}")
                    continue
                
                # Step 3: 推理和后处理重命名
                self.inference(input_dir=WORKSPACE_DIR, output_dir=DONE_DIR, checkpoint_name="checkpoint_best.pth")
                try:
                    os.rename(os.path.join(DONE_DIR, "PDAC_00.nii.gz"), os.path.join(DONE_DIR, task_data["seg_name"]))
                    logging.info(f"daemon: 推理结果重命名成功：{task_data['seg_name']}")
                except Exception as e:
                    logging.error(f"daemon: 未知文件重命名错误（Step 3）：{e}")
                    continue
        except KeyboardInterrupt:
            pass
        finally:
            socket.close()
            logging.info("daemon: >>>=== 进程守护者 Daemon 关闭成功 ===<<<")
            context.term()

    def clear_cache(self):
        # if os.path.exists(MQ_CACHE_FILE):
        #     os.remove(MQ_CACHE_FILE)
        self.clear_folder(MQ_CACHE_DIR)
        self.clear_folder(UNDONE_DIR)
        self.clear_folder(WORKSPACE_DIR)
        self.clear_folder(DONE_DIR)
        self.clear_folder(LOG_DIR)

    def clear_folder(self, folder_path):
        if os.path.exists(folder_path):
            shutil.rmtree(folder_path)
        os.makedirs(folder_path)

    def setup_logger(self, log_file=None, level=logging.INFO):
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
    
    def inference(self, input_dir, output_dir, checkpoint_name="checkpoint_best.pth"):
        cmd = ('srun -p gpu_5090 --gpus=1 -n 1 nnUNetv2_predict '
               f'-i "{input_dir}" '
               f'-o "{output_dir}" '
               '-d 78 -c 3d_fullres -f 0 '
               f'-chk "{checkpoint_name}"')
        
        res = run_command_in_conda(cmd, conda_env=NNUNET_ENV_NAME, 
                                   work_dir=NNUNET_WORK_DIR, env_vars=NNUNET_ENV_VARS)

        if res.returncode == 0:
            logging.info("daemon: ------ 进程守护者 Daemon 推理成功 ------")
            logging.info(res.stdout)
        else:
            logging.error("daemon: ------ 进程守护者 Daemon 推理失败 ------")
            logging.error(res.stderr)

if __name__ == "__main__":
    daemon = Daemon()