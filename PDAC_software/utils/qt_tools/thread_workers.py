import logging
import os
from PyQt6.QtCore import QObject, pyqtSignal, QThread
import time

from algorithm.PDAC_tools.algo_surrounding import Calc_Hugging
from algorithm.PDAC_tools.algo_thin import Calc_Thin
from algorithm.PDAC_tools.nii_storage import NII_3D_Image as N3img

from utils.networks.connector import ServerConnector
from utils.networks.online_inference import online_inference

class Calcs_Init_Worker(QObject):
    # 定义信号：用于向主线程发送结果或进度
    progress = pyqtSignal(str)      # 进度 (0-100)
    result_ready = pyqtSignal(tuple)
    result = pyqtSignal(str)        # 最终结果
    finished = pyqtSignal()         # 任务完成

    def __init__(self, seg_path, cache_dir, use_cache):
        super().__init__()
        self.seg_path = seg_path
        self.cache_dir = cache_dir
        self._is_running = True
        self.use_cache = use_cache
        self.cache_thin_art = os.path.join(self.cache_dir, "calc_thin_art")
        self.cache_thin_ven = os.path.join(self.cache_dir, "calc_thin_ven")
        os.makedirs(self.cache_thin_art, exist_ok=True)
        os.makedirs(self.cache_thin_ven, exist_ok=True)

    def do_work(self):
        if self.use_cache:
            self.work_wi_cache()
            # try:
            #     self.work_wi_cache()
            # except Exception as e:
            #     self.progress.emit(f"缓存初始化失败，改用直接初始化：{e}")
            #     self.work_wo_cache()
        else:
            self.work_wo_cache()
    def work_wi_cache(self):
        calc_hugging = Calc_Hugging.init_by_path(self.seg_path)
        self.progress.emit("  Step (1/3): 包绕角度初始化已完成")
        calc_thin_art = Calc_Thin.init_by_cache(self.cache_thin_art)
        self.progress.emit("  Step (2/3): 动脉狭窄形变缓存初始化已完成")
        calc_thin_ven = Calc_Thin.init_by_cache(self.cache_thin_ven)
        self.progress.emit("  Step (3/3): 静脉狭窄形变缓存初始化已完成")

        init_result = (calc_hugging, calc_thin_art, calc_thin_ven)           
        self.result_ready.emit(init_result)
        self.finished.emit()

    def work_wo_cache(self):
        calc_hugging = Calc_Hugging.init_by_path(self.seg_path)
        self.progress.emit("  Step (1/3): 包绕角度初始化已完成")
        calc_thin_art = Calc_Thin.init_by_path(self.seg_path, vss_id=N3img.ART)
        calc_thin_art.save_cache(self.cache_thin_art)
        self.progress.emit("  Step (2/3): 动脉狭窄形变初始化已完成")
        self.progress.emit(f"              动脉狭窄形变已缓存至{self.cache_thin_art}")
        calc_thin_ven = Calc_Thin.init_by_path(self.seg_path, vss_id=N3img.VEN)
        calc_thin_ven.save_cache(self.cache_thin_ven)
        self.progress.emit("  Step (3/3): 静脉狭窄形变初始化已完成")
        self.progress.emit(f"              静脉狭窄形变已缓存至{self.cache_thin_ven}")

        init_result = (calc_hugging, calc_thin_art, calc_thin_ven)           
        self.result_ready.emit(init_result)
        self.finished.emit()

    def stop(self):
        """可选：支持中途停止"""
        self._is_running = False


class Online_Seg_Worker(QObject):
    # 定义信号：用于向主线程发送结果或进度
    progress = pyqtSignal(str)
    result = pyqtSignal(tuple)

    def __init__(self, image_art_path, image_ven_path, seg_save_dir, 
                 host, port, username, password,
                 ol_conda_path, ol_conda_env_name, ol_server_dir, ol_mandeville):
        super().__init__()
        self.image_art_path = image_art_path
        self.image_ven_path = image_ven_path
        self.seg_save_dir = seg_save_dir

        self.host, self.port, self.username, self.password = host, port, username, password
        self.ol_conda_path, self.ol_conda_env_name, self.ol_server_dir = ol_conda_path, ol_conda_env_name, ol_server_dir
        self.ol_mandeville = ol_mandeville

        self._is_running = True

    def do_work(self):
        logging.info("正在初始化 SSH 连接...")
        with ServerConnector(host=self.host, port=self.port, username=self.username, 
                             password=self.password, timeout=10, 
                             mandeville=self.ol_mandeville, conda_path=self.ol_conda_path) as connector:
            status = False
            try:
                status, save_path = online_inference(connector, 
                                                     image_art_path=self.image_art_path, 
                                                     image_ven_path=self.image_ven_path,
                                                     ol_conda_env_name=self.ol_conda_env_name, 
                                                     ol_server_dir=self.ol_server_dir,
                                                     save_dir=self.seg_save_dir)
                
            except Exception as e:
                self.result.emit((False, f"推理失败：{e}"))
            
            if status:
                self.result.emit((True, save_path))
            else:
                self.result.emit((False, f"推理失败：{self.image_art_path}"))

    def stop(self):
        """可选：支持中途停止"""
        self._is_running = False