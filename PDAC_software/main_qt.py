import shutil
import os, sys, time, json, copy, logging
from datetime import datetime
from utils.fileio.path_manager import get_path_hash
from window import Ui_MainWindow

from PyQt6.QtWidgets import QApplication, QMainWindow, QButtonGroup, QDialog, QListWidgetItem, QMessageBox
from PyQt6.QtGui import QPixmap, QIcon
from PyQt6.QtCore import QThread


from utils.qt_tools.file_selector import select_nii_file, select_directory
from utils.qt_tools.overwrite_widgets import ClickLabel
from utils.qt_tools.tabel_manager import make_asp_data, make_ova_data, setup_table
from utils.qt_tools.thread_workers import Calcs_Init_Worker, Online_Seg_Worker
from utils.qt_tools.loading_widgets import LoadingWidget
from utils.qt_tools.settings_dialog import SettingsDialog
from utils.qt_tools.qpixmap_manager import QPixmap_2D  # 用于绘制 2D 图像的 QPixmap
from utils.qt_tools.color_mapper import AdaptiveColorMapper

from utils.fileio.nii_manager import NII_3D_Image, NII_3D_Label
from utils.fileio.log_manager import log_info, setup_logger

from utils.deprecated import deprecated

from utils.constants import (
    DEFAULT_IMAGE_DIR, DEFAULT_LABEL_DIR, DEFAULT_OUTPUT_DIR, CACHE_ROOT,
    
    UI_MAX_LOG_LINES, 
    UI_AXIS_LINE_COLOR, UI_AXIS_LINE_WIDTH, UI_AXIS_LINE_STYLE,
    UI_DEFAULT_OPACITY,

    OL_HOST, OL_PORT, OL_USERNAME, OL_PASSWORD, OL_MANDEVILLE,
    OL_CONDA_PATH, OL_CONDA_ENV_NAME, OL_SERVER_DIR,

    CT_ObJ_MAP, CT_ART_ID, CT_TUM_ID, CT_VEN_ID, CT_PANCREAS_ID
)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)  # 将 UI 应用到当前窗口

        self._init_variables()
        self._init_buttons()
        self._init_click_label()
        self._init_loading_spinner()
        self._init_toolbox()
        self._init_image_switch()
        self._init_label_switch()
        self._init_pos_adjuster()
        self._init_pannel_selector()
        self._init_win_adjuster()
        self._init_opacity_adjuster()
        # self._init_welcome_page()
        

    # region 初始化函数
    # 均无参数，在 __init__ 中调用

    def _init_variables(self):
        """初始化各种默认变量值，赋值 label 初始值"""
        # 默认目录初始化
        self.default_image_dir, self.default_label_dir = DEFAULT_IMAGE_DIR, DEFAULT_LABEL_DIR
        
        # 在线分割保存目录初始化
        self.seg_save_dir = DEFAULT_OUTPUT_DIR
        self.ui.lineEdit_save_path.setText(self.seg_save_dir)

        # 图像变量初始化
        self.image_vis, self.label_vis = None, None  # 当前显示的套件

        self.image_art, self.image_art_path = None, None
        self.image_ven, self.image_ven_path = None, None

        self.label_seg, self.label_seg_path = None, None

        self.label_art_brc = None
        self.label_ven_brc = None

        self.label_id = 1  # 用于辨别当前用户选择了哪个 label 类型
        
        self.pos = None  # 光标位置 (z, x, y)
        self.window = None  # CT 视窗 (min, max)
        self.paint_axis = True
        self.seg_color_map = AdaptiveColorMapper()

        # 分支变量初始化
        self.branch_art_dict, self.branch_ven_dict = {}, {}

        # 光标轴线参数初始化
        self.axis_line_color = UI_AXIS_LINE_COLOR
        self.axis_line_width = UI_AXIS_LINE_WIDTH
        self.axis_line_style = UI_AXIS_LINE_STYLE

        # 特征计算器初始化
        self.calc_hugging, self.calc_thin_art, self.calc_thin_ven = None, None, None

        # 在线推理参数初始化
        self.ol_host, self.ol_port, self.ol_username, self.ol_password = OL_HOST, OL_PORT, OL_USERNAME, OL_PASSWORD
        self.ol_mandeville = OL_MANDEVILLE
        self.ol_conda_path, self.ol_conda_env_name, self.ol_server_dir = OL_CONDA_PATH, OL_CONDA_ENV_NAME, OL_SERVER_DIR

    def _init_buttons(self):
        """初始化按钮逻辑"""
        self.ui.pushButton_add_image_art.clicked.connect(self.on_add_nii)
        self.ui.pushButton_add_image_ven.clicked.connect(self.on_add_nii)
        self.ui.pushButton_add_label.clicked.connect(self.on_add_nii)
        self.ui.pushButton_adjust_win_1.clicked.connect(self.on_adjust_win)
        self.ui.pushButton_adjust_win_2.clicked.connect(self.on_adjust_win)
        self.ui.pushButton_select_save_dir.clicked.connect(self.on_select_save_dir)
        self.ui.pushButton_seg.clicked.connect(self.on_seg)

        self.ui.pushButton_calc_init.clicked.connect(self.on_init_calc)
        self.ui.pushButton_calc_init.setEnabled(False)
        self.ui.pushButton_calc_feat.clicked.connect(self.on_calc_feat)
        self.ui.pushButton_calc_feat.setEnabled(False)

        self.ui.pushButton_seg_settings.clicked.connect(self.on_seg_settings)

        self.ui.pushButton_create_branch.clicked.connect(self.on_create_branch)
        self.ui.pushButton_delete_branch.clicked.connect(self.on_delete_branch)
        self.ui.listWidget_branch.itemClicked.connect(self.on_branch_list_item_clicked)

        self.ui.pushButton_flood.clicked.connect(self.on_flood)
        self.ui.pushButton_deflood.clicked.connect(self.on_deflood)


    def _init_click_label(self):
        """将 label 替换为可以点击的 ClickLabel 【关键】"""
        def _replace_by_click_label(original_label):
            # 创建新的可点击标签
            clickable_label = ClickLabel()
            clickable_label.setObjectName(original_label.objectName())  # 保持相同对象名称

            # 沿用最小尺寸
            original_min_size = original_label.minimumSize()
            min_width = original_min_size.width()
            min_height = original_min_size.height()
            clickable_label.setMinimumSize(min_width, min_height)
            
            # 连接点击事件
            # clickable_label.clicked.connect(self.on_label_clicked_rel)

            # # 连接拖拽事件
            # clickable_label.drag_started.connect(self.on_label_drag_started)
            # clickable_label.drag_moved.connect(self.on_label_drag_moved)
            # clickable_label.drag_ended.connect(self.on_label_drag_ended)
            
            # 从布局中移除旧标签并添加新标签
            layout = original_label.parentWidget().layout()
            layout.replaceWidget(original_label, clickable_label)
            original_label.deleteLater()  # 删除旧标签

            return clickable_label
        
        self.ui.label_image_1 = _replace_by_click_label(self.ui.label_image_1)
        self.ui.label_image_2 = _replace_by_click_label(self.ui.label_image_2)
        self.ui.label_image_3 = _replace_by_click_label(self.ui.label_image_3)

        for label_image in [self.ui.label_image_1, self.ui.label_image_2, self.ui.label_image_3]:
            # # 连接点击事件
            # clickable_label.clicked.connect(self.on_label_clicked_rel)
            # 这里因为点击事件实际上和拖拽事件冲突了，所以不加点击事件，将所有点击逻辑放在拖拽结束

            # 连接拖拽事件
            label_image.drag_started.connect(self.on_label_drag_started)
            label_image.drag_moved.connect(self.on_label_drag_moved)
            label_image.drag_ended.connect(self.on_label_drag_ended)

    def _init_loading_spinner(self):
        """初始化加载动画组件"""
        self.loading_spinner = LoadingWidget()

        # 用加载变量的 widget 替换预约好的 label
        self.ui.horizontalLayout_15.replaceWidget(self.ui.label_loading, self.loading_spinner)
        self.ui.label_loading.deleteLater()  # 删除旧 label
        self.loading_spinner.hide()

    def _init_toolbox(self):
        self.toolbox_titles = {i: self.ui.toolBox.itemText(i) for i in range(self.ui.toolBox.count())}
        self.toolbox_prefix_act, self.toolbox_prefix_inact = "▼   ", "▶   "
        self.ui.toolBox.currentChanged.connect(self.on_toolbox_changed)
        self.ui.toolBox.setCurrentIndex(0)

    def _init_image_switch(self):
        """初始化图像选择器组件"""
        self.radioButton_group_image_switch = QButtonGroup(self)
        self.radioButton_group_image_switch.addButton(self.ui.radioButton_image_art)
        self.radioButton_group_image_switch.addButton(self.ui.radioButton_image_ven)

        self.radioButton_group_image_switch.setId(self.ui.radioButton_image_art, 1)
        self.radioButton_group_image_switch.setId(self.ui.radioButton_image_ven, 2)

        self.radioButton_group_image_switch.idClicked.connect(self.on_switch_image)

    def _init_label_switch(self):
        """初始化标签选择器组件"""
        self.radioButton_group_label_switch = QButtonGroup(self)
        self.radioButton_group_label_switch.addButton(self.ui.radioButton_label_seg)
        self.radioButton_group_label_switch.addButton(self.ui.radioButton_label_art)
        self.radioButton_group_label_switch.addButton(self.ui.radioButton_label_ven)
        self.radioButton_group_label_switch.addButton(self.ui.radioButton_label_none)

        self.radioButton_group_label_switch.setId(self.ui.radioButton_label_seg, 1)
        self.radioButton_group_label_switch.setId(self.ui.radioButton_label_art, 2)
        self.radioButton_group_label_switch.setId(self.ui.radioButton_label_ven, 3)
        self.radioButton_group_label_switch.setId(self.ui.radioButton_label_none, 4)

        self.radioButton_group_label_switch.idClicked.connect(self.on_switch_label)
        self.ui.radioButton_label_seg.setChecked(True)
        self.ui.radioButton_label_art.setEnabled(False)
        self.ui.radioButton_label_ven.setEnabled(False)
        
        self.branch_widget_list = [self.ui.horizontalLayout_branch_1, 
                                   self.ui.horizontalLayout_branch_2, 
                                   self.ui.horizontalLayout_branch_3]
        
        self.on_switch_label(1)  # 这里默认调用一次，防止逻辑错误
        
    def _init_pos_adjuster(self):
        """初始化光标位置调节器"""
        # self.ui.verticalScrollBar_1.setDisabled(True)  # TODO: 滚动条有 bug，以后再考虑修
        # self.ui.verticalScrollBar_2.setDisabled(True)
        # self.ui.verticalScrollBar_3.setDisabled(True)
        # self.ui.verticalScrollBar_1.valueChanged.connect(self.on_scroll_pos)
        # self.ui.verticalScrollBar_2.valueChanged.connect(self.on_scroll_pos)
        # self.ui.verticalScrollBar_3.valueChanged.connect(self.on_scroll_pos)

        self.ui.pushButton_go_pos.clicked.connect(self.on_go_pos)
        
        # 连接滚轮事件
        self.ui.label_image_1.wheel_up.connect(self.on_label_wheel_up)  
        self.ui.label_image_1.wheel_down.connect(self.on_label_wheel_down)
        self.ui.label_image_2.wheel_up.connect(self.on_label_wheel_up)
        self.ui.label_image_2.wheel_down.connect(self.on_label_wheel_down)
        self.ui.label_image_3.wheel_up.connect(self.on_label_wheel_up)
        self.ui.label_image_3.wheel_down.connect(self.on_label_wheel_down)

    def _init_pannel_selector(self):
        """初始化图像面板选择器组件（选择动脉/静脉）"""
        self.radioButton_group_pannel_selector = QButtonGroup(self)
        self.radioButton_group_pannel_selector.addButton(self.ui.radioButton_1)
        self.radioButton_group_pannel_selector.addButton(self.ui.radioButton_2)
        self.radioButton_group_pannel_selector.addButton(self.ui.radioButton_3)

    def _init_win_adjuster(self):
        """初始化窗宽窗位调节器"""
        self.ui.spinBox_win_pos.setRange(-1000, 1000)
        self.ui.spinBox_win_width.setRange(1, 1000)
        self.ui.spinBox_win_min.setRange(-1000, 1000)
        self.ui.spinBox_win_max.setRange(-1000, 1000)

    def _init_opacity_adjuster(self):
        """初始化分割掩码透明度调节器"""
        self.opacity = UI_DEFAULT_OPACITY
        self.ui.label_opacity.setText(f"{self.opacity:.2f}")
        self.ui.horizontalSlider_opacity.setValue(int(self.opacity * 100))
        self.ui.horizontalSlider_opacity.valueChanged.connect(self.on_adjust_opacity)

    def _init_welcome_page(self):
        """初始化欢迎页面"""
        pixmap = QPixmap(r"example.png")
        self.ui.label_image_1.setPixmap(pixmap)

    # endregion






    # region 事件处理函数
    # 均被绑定在某些操作上，不可以直接调用

    def on_label_clicked_rel(self, x, y):
        if self.image_vis:
            sender = self.sender()
            self.update_pos_by_mouse(sender, x, y, act="clicked")
        
    def on_label_clicked_raw(self, x, y):
        """处理原始像素坐标点击事件"""
        print(f"原始坐标点击: ({x}, {y})")

    def on_label_drag_started(self, x, y):
        if self.image_vis:
            sender = self.sender()
            self.update_pos_by_mouse(sender, x, y, act="drag_started")

    def on_label_drag_moved(self, x, y):
        if self.image_vis:
            sender = self.sender()
            self.update_pos_by_mouse(sender, x, y, act="drag_moved")

    def on_label_drag_ended(self, x, y):
        if self.image_vis:
            sender = self.sender()
            self.update_pos_by_mouse(sender, x, y, act="drag_ended")

    def on_label_wheel_up(self):
        """处理滚轮向上滚动事件"""
        if self.image_vis:
            sender = self.sender()
            pannel_id = self.get_pannel_id(sender)
            self.pos = list(self.pos)
            if pannel_id == 1 and self.ui.radioButton_1.isChecked():
                self.pos[0] += 1
                self.pos = self.get_safe_pos(self.pos)
            elif pannel_id == 2 and self.ui.radioButton_2.isChecked():
                self.pos[1] += 1
                self.pos = self.get_safe_pos(self.pos)
            elif pannel_id == 3 and self.ui.radioButton_3.isChecked():
                self.pos[2] += 1
                self.pos = self.get_safe_pos(self.pos)
            self.update_pannel(called_by="wheel_up")
        
    def on_label_wheel_down(self):
        """处理滚轮向下滚动事件"""
        if self.image_vis:
            sender = self.sender()
            pannel_id = self.get_pannel_id(sender)
            self.pos = list(self.pos)
            if pannel_id == 1 and self.ui.radioButton_1.isChecked():
                self.pos[0] -= 1
                self.pos = self.get_safe_pos(self.pos)
            elif pannel_id == 2 and self.ui.radioButton_2.isChecked():
                self.pos[1] -= 1
                self.pos = self.get_safe_pos(self.pos)
            elif pannel_id == 3 and self.ui.radioButton_3.isChecked():
                self.pos[2] -= 1
            self.update_pannel(called_by="wheel_down")

    @deprecated("不需要处理原始坐标，只需要相对值")
    def on_raw_label_drag_moved(self, x, y):
        """处理拖拽移动事件（原始坐标）"""
        sender = self.sender()
        object_name = sender.objectName()
        print(f"{object_name} 原始坐标拖拽移动: ({x}, {y})")

    def on_add_nii(self):
        sender = self.sender()
        if sender == self.ui.pushButton_add_image_art:
            self.load_image(type="art")
        elif sender == self.ui.pushButton_add_image_ven:
            self.load_image(type="ven")
        elif sender == self.ui.pushButton_add_label:
            self.load_seg()

    def on_select_save_dir(self):
        self.seg_save_dir = select_directory(self)
        self.ui.lineEdit_save_path.setText(self.seg_save_dir)

    def on_go_pos(self):
        self.pos = (self.ui.spinBox_posZ.value(),
                    self.ui.spinBox_posX.value(),
                    self.ui.spinBox_posY.value())
        self.update_pannel(called_by="go_pos")
    
    def on_scroll_pos(self):
        if self.image_vis is None: return
        sender = self.sender()
        ratio = (sender.value() - sender.minimum()) / (sender.maximum() - sender.minimum())
        if sender == self.ui.verticalScrollBar_1:
            value = min(int(ratio * self.image_vis.shape[0]), self.image_vis.shape[0] - 1)
            self.pos = (value, self.pos[1], self.pos[2])
            self.update_pannel(called_by="scroll_pos")
        elif sender == self.ui.verticalScrollBar_2:
            value = min(int(ratio * self.image_vis.shape[1]), self.image_vis.shape[1] - 1)
            self.pos = (self.pos[0], value, self.pos[2])
            self.update_pannel(called_by="scroll_pos")
        elif sender == self.ui.verticalScrollBar_3:
            value = min(int(ratio * self.image_vis.shape[2]), self.image_vis.shape[2] - 1)
            self.pos = (self.pos[0], self.pos[1], value)
            self.update_pannel(called_by="scroll_pos")
        
    def on_adjust_opacity(self):
        self.opacity = self.ui.horizontalSlider_opacity.value() / 100
        self.ui.label_opacity.setText(f"{self.opacity:.2f}")
        if self.image_vis:
            self.update_pannel()

    def on_init_calc(self):
        self.mt_init_calcs(self.label_seg_path)

    def on_calc_feat(self):
        if self.image_vis is None: return
        if self.calc_hugging is None: return
        if self.calc_thin_art is None: return
        if self.calc_thin_ven is None: return

        start = time.perf_counter()
        log_info(f"正在于 {self.pos} 处计算特征 ...", type="info", log_func=self.update_logger)
        self.update_feat()
        end = time.perf_counter()
        elapsed = end - start
        log_info(f"特征计算完成，耗时 {elapsed:.6f} 秒", type="info", log_func=self.update_logger)

    def on_seg(self):
        if self.image_art_path is None:
            log_info("请先载入动脉图像", type="error", log_func=self.update_logger)
            return
        if self.image_ven_path is None:
            log_info("请先载入静脉图像", type="error", log_func=self.update_logger)
            return
        self.ui.pushButton_seg.setEnabled(False)
        self.start_loading()
        self.mt_online_seg()

    def on_adjust_win(self):
        if self.image_vis:
            sender = self.sender()
            if sender == self.ui.pushButton_adjust_win_1:
                win_pos, win_width = self.ui.spinBox_win_pos.value(), self.ui.spinBox_win_width.value()
                self.window = (win_pos - win_width, win_pos + win_width)
                log_info(f"视窗设置为：{self.window}", type="info", log_func=self.update_logger)
                
            elif sender == self.ui.pushButton_adjust_win_2:
                win_min, win_max = self.ui.spinBox_win_min.value(), self.ui.spinBox_win_max.value()
                if win_min < win_max:
                    self.window = (win_min, win_max)
                    log_info(f"视窗设置为：{self.window}", type="info", log_func=self.update_logger)
                else:
                    log_info(f"窗宽设置错误：最小值{win_min}不能小于最大值{win_max}", 
                             type="error", log_func=self.update_logger)
            
            self.ui.spinBox_win_pos.setValue((self.window[0] + self.window[1]) // 2)
            self.ui.spinBox_win_width.setValue(self.window[1] - self.window[0])
            self.ui.spinBox_win_min.setValue(self.window[0])
            self.ui.spinBox_win_max.setValue(self.window[1])

            self.image_art.win = self.window
            self.image_art.update_win()
            self.image_ven.win = self.window
            self.image_ven.update_win()

            self.update_pannel(called_by="adjust_win")

    def on_switch_image(self, id):
        if id == 1:
            if self.image_art:
                self.image_vis = self.image_art
                self.update_pannel(called_by="switch_image")
        elif id == 2:
            if self.image_ven:
                self.image_vis = self.image_ven
                self.update_pannel(called_by="switch_image")

    def on_switch_label(self, id):
        def undo_checked(id):
            """正常情况下，不会出现需要回退按钮状态的情况，这里只是以防万一"""
            self.radioButton_group_label_switch.button(id).setChecked(True)

        def set_branch_visible(visible):
            for item in self.branch_widget_list:
                # 如果是布局（有 count 方法），对其子 widget 逐个设置可见性
                if hasattr(item, "count") and callable(getattr(item, "count")):
                    for i in range(item.count()):
                        child_item = item.itemAt(i)
                        if child_item is None: 
                            continue
                        w = child_item.widget()
                        if w is not None:
                            w.setVisible(visible)
                else:
                    # 否则假定是 QWidget，直接设置（捕获异常以防万一）
                    try:
                        item.setVisible(visible)
                    except Exception:
                        pass

        if id == 1:  # seg
            self.label_vis = self.label_seg
            self.label_id = 1
            set_branch_visible(False)

        elif id == 2:  # art
            if self.calc_thin_art is None:
                log_info("请先完成特征计算器的初始化，再执行动脉分段标签", type="error", log_func=self.update_logger)
                undo_checked(self.label_id)
                return
            """注意：这里的规范是复制一份原始分割标签，然后将 branch_mat 赋值进去"""
            if not self.calc_thin_art.branch_inited:
                self.calc_thin_art.init_branch(branch_num=20)
            self.label_art_brc = copy.deepcopy(self.label_seg)
            self.label_art_brc.set_image(self.calc_thin_art.get_branch_mat())
            self.label_vis = self.label_art_brc
            self.label_id = 2
            set_branch_visible(True)

        elif id == 3:  # ven
            if self.calc_thin_ven is None:
                log_info("请先完成特征计算器的初始化，再执行静脉分段标签", type="error", log_func=self.update_logger)
                undo_checked(self.label_id)
                return
            if not self.calc_thin_ven.branch_inited:
                self.calc_thin_ven.init_branch(branch_num=20)
            self.label_ven_brc = copy.deepcopy(self.label_seg)
            self.label_ven_brc.set_image(self.calc_thin_ven.get_branch_mat())
            self.label_vis = self.label_ven_brc
            self.label_id = 3
            set_branch_visible(True)

        elif id == 4:  # none
            self.label_vis = None
            self.label_id = 4
            set_branch_visible(False)

        self.update_pannel(called_by="switch_label")

    def on_seg_settings(self):
        seg_params = [
            ("服务器地址", self.ol_host, str),
            ("服务器端口", self.ol_port, int),
            ("用户名", self.ol_username, str),
            ("密码", self.ol_password, str),
            ("conda 环境路径", self.ol_conda_path, str),
            ("conda 环境名",  self.ol_conda_env_name, str),
            ("守护者路径", self.ol_server_dir, str),
            ("曼德维尔点", self.ol_mandeville, str),
        ]
        dialog = SettingsDialog(seg_params, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            seg_params = dialog.get_values()
            self.ol_host = seg_params[0][1]
            self.ol_port = seg_params[1][1]
            self.ol_username = seg_params[2][1]
            self.ol_password = seg_params[3][1]
            self.ol_conda_path = seg_params[4][1]
            self.ol_conda_env_name = seg_params[5][1]
            self.ol_server_dir = seg_params[6][1]
            self.ol_mandeville = seg_params[7][1]

    def on_toolbox_changed(self, index):
        for i in range(self.ui.toolBox.count()):
            self.ui.toolBox.setItemText(i, (f"{self.toolbox_prefix_act if i == index else self.toolbox_prefix_inact}"
                                            f"{self.toolbox_titles[i]}"))
    
    def on_create_branch(self):
        # 这里应该不太可能，只有在动脉或静脉的标签被激活的情况下这个按钮才出现，但是以防万一
        if self.label_id not in [2, 3]: return

        branch_dict = self.branch_art_dict if self.label_id == 2 else self.branch_ven_dict

        branch_id, branch_mean = self.ui.spinBox_branch_id.value(), self.ui.lineEdit_branch_mean.text()
        # self.ui.lineEdit_branch_mean.clear()
        if branch_id in branch_dict:  # 删除并重建
            log_info(f"分支 {branch_id} 已经存在，修改含义为：“{branch_mean}”", type="info", log_func=self.update_logger)

            item_old = branch_dict[branch_id]["item"]
            row = self.ui.listWidget_branch.row(item_old)  # 提取行号来删除
            if row != -1: self.ui.listWidget_branch.takeItem(row)
        else:  # 新建
            log_info(f"分支 {branch_id} 已经创建，含义设置为：“{branch_mean}”", type="info", log_func=self.update_logger)
        item = QListWidgetItem(f"{branch_id} : {branch_mean}")
        self.ui.listWidget_branch.addItem(item)
        branch_dict[branch_id] = {"branch_mean": branch_mean, "item": item}
    
    def on_delete_branch(self):
        # 这里应该不太可能，只有在动脉或静脉的标签被激活的情况下这个按钮才出现，但是以防万一
        if self.label_id not in [2, 3]: return

        branch_dict = self.branch_art_dict if self.label_id == 2 else self.branch_ven_dict

        branch_id = self.ui.spinBox_branch_id.value()
        item_old = branch_dict[branch_id]["item"]
        row = self.ui.listWidget_branch.row(item_old)  # 提取行号来删除
        if row != -1: 
            self.ui.listWidget_branch.takeItem(row)
            log_info(f"分支 {branch_id} 已经清除", type="info", log_func=self.update_logger)

    def on_branch_list_item_clicked(self, item):
        # 这里应该不太可能，只有在动脉或静脉的标签被激活的情况下这个按钮才出现，但是以防万一
        if self.label_id not in [2, 3]: return

        branch_id = int(item.text().split(":")[0])

        if self.label_id == 2:
            self.calc_thin_art.set_branch_by_pos(self.pos, branch_id)
            self.label_art_brc = copy.deepcopy(self.label_seg)
            self.label_art_brc.set_image(self.calc_thin_art.get_branch_mat())
            self.label_vis = self.label_art_brc
        else:
            self.calc_thin_ven.set_branch_by_pos(self.pos, branch_id)
            self.label_ven_brc = copy.deepcopy(self.label_seg)
            self.label_ven_brc.set_image(self.calc_thin_ven.get_branch_mat())
            self.label_vis = self.label_ven_brc

        self.update_pannel(called_by="on_branch_list_item_clicked")

    def on_flood(self):
        pass

    def on_deflood(self):
        pass

    # endregion






    # region 多线程函数
    # mt 表示多线程（multithread），无后缀为入口函数，info 表示中间返回信息函数，fin 函数为结束函数

    def mt_init_calcs(self, seg_path):
        
        def ask_use_cache():
            msg = QMessageBox(self)
            msg.setWindowTitle("使用缓存")
            msg.setText("已找到当前图像分割掩码的缓存，是否使用？")

            # 添加标准按钮（Yes / No）
            msg.setStandardButtons(
                QMessageBox.StandardButton.Yes | 
                QMessageBox.StandardButton.No
            )
            msg.setDefaultButton(QMessageBox.StandardButton.No)

            # 🔑 关键：获取按钮对象并修改文字
            yes_button = msg.button(QMessageBox.StandardButton.Yes)
            no_button = msg.button(QMessageBox.StandardButton.No)
            
            yes_button.setText("是")
            no_button.setText("否")

            # 显示对话框并获取结果
            reply = msg.exec()
            return reply == QMessageBox.StandardButton.Yes

        # 创建线程和 worker
        cache_name = f"seg-{get_path_hash(seg_path)}"
        cache_dir = os.path.join(CACHE_ROOT, cache_name)
        
        if os.path.exists(cache_dir): 
            use_cache = ask_use_cache()
            if use_cache: 
                log_info(f"已找到缓存，正在使用缓存", type="info", log_func=self.update_logger)
            else:
                log_info(f"已找到缓存但不适用，该缓存将被删除，即将重新开始计算", type="info", log_func=self.update_logger)
                shutil.rmtree(cache_dir)
                os.makedirs(cache_dir, exist_ok=True)
        else:
            use_cache = False
            os.makedirs(cache_dir, exist_ok=True)
            log_info(f"未命中任何缓存，即将重新开始计算", type="info", log_func=self.update_logger)

        self.thread = QThread()
        self.worker = Calcs_Init_Worker(seg_path=seg_path, cache_dir=cache_dir, use_cache=use_cache)
        self.worker.moveToThread(self.thread)

        # 连接信号
        self.thread.started.connect(self.worker.do_work)
        self.worker.progress.connect(self.mt_init_calcs_info)
        self.worker.result_ready.connect(self.mt_init_calcs_fin)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)

        self.thread.start()
        log_info(f"正在执行特征解析预处理，请耐心等候", type="info", log_func=self.update_logger)
        self.start_loading()

        # 同时只能做一件事
        self.ui.pushButton_calc_init.setEnabled(False)
        self.ui.pushButton_seg.setEnabled(False)

    def mt_init_calcs_info(self, info):
        log_info(info, type="info", log_func=self.update_logger)

    def mt_init_calcs_fin(self, init_result):
        self.calc_hugging, self.calc_thin_art, self.calc_thin_ven = init_result
        log_info(f"特征解析预处理已完成", type="info", log_func=self.update_logger)
        self.ui.pushButton_calc_feat.setEnabled(True)

        # 必须在特征计算器初始化完成之后才能使用分段标签按钮
        self.ui.radioButton_label_art.setEnabled(True)
        self.ui.radioButton_label_ven.setEnabled(True)
        self.stop_loading()

        # 同时只能做一件事
        self.ui.pushButton_calc_init.setEnabled(True)
        self.ui.pushButton_seg.setEnabled(True)

    def mt_online_seg(self):
        # 创建线程和 worker
        self.thread_online_seg = QThread()
        self.worker_online_seg = Online_Seg_Worker(
            # 1. 输入图像路径
            image_art_path=self.image_art_path, image_ven_path=self.image_ven_path, 
            # 2. 输出保存路径
            seg_save_dir=self.seg_save_dir,
            # 3. SSH 登录信息
            host=self.ol_host, port=self.ol_port, username=self.ol_username, password=self.ol_password,
            # 4. 运行环境信息
            ol_conda_path=self.ol_conda_path, ol_conda_env_name=self.ol_conda_env_name, ol_server_dir=self.ol_server_dir,
            # 5 数据路径信息
            ol_mandeville=self.ol_mandeville
            )
        
        self.worker_online_seg.moveToThread(self.thread_online_seg)

        # 连接信号
        self.thread_online_seg.started.connect(self.worker_online_seg.do_work)
        self.worker_online_seg.result.connect(self.mt_online_seg_fin)
        self.worker_online_seg.result.connect(self.thread_online_seg.quit)
        self.worker_online_seg.result.connect(self.worker_online_seg.deleteLater)
        self.thread_online_seg.finished.connect(self.thread_online_seg.deleteLater)

        self.thread_online_seg.start()
        log_info(f"正在等待远程服务器响应...", type="info", log_func=self.update_logger)
        self.start_loading()

        # 同时只能做一件事
        self.ui.pushButton_calc_init.setEnabled(False)
        self.ui.pushButton_seg.setEnabled(False)

    def mt_online_seg_info(self):
        pass

    def mt_online_seg_fin(self, result):
        status, info = result
        if status:
            log_info(f"推理成功：分割结果位于 {info}", type="info", log_func=self.update_logger)
            self.stop_loading()
            self.ui.pushButton_seg.setEnabled(True)
            self.load_seg(nii_file_path=info)
        else:
            log_info(f"推理失败：{info}", type="error", log_func=self.update_logger)
            self.stop_loading()
            self.ui.pushButton_seg.setEnabled(True)

        # 同时只能做一件事
        self.ui.pushButton_calc_init.setEnabled(True)
        self.ui.pushButton_seg.setEnabled(True)
    # endregion

    
    
    
    
    
    # region 逻辑功能函数
    # 提供丰富的行为逻辑，被上面的各种函数调用
    
    def load_image(self, type):
        if not os.path.exists(self.default_image_dir):
            self.default_image_dir = ""
        nii_file_path = select_nii_file(self, directory=self.default_image_dir)
        log_info(f"正在读取图像文件: {nii_file_path}", type="info", log_func=self.update_logger)

        if nii_file_path:
            self.default_image_dir = os.path.dirname(nii_file_path)
        
        try:
            self.image_vis = NII_3D_Image(nii_file_path, win=self.window)
        except Exception as e:
            log_info(f"图像文件读取失败: {e}", type="error", log_func=self.update_logger)
            return
        log_info(f"图像文件读取成功", type="info", log_func=self.update_logger)

        self.pos = self.image_vis.get_default_pos()

        self.ui.spinBox_posZ.setRange(0, self.image_vis.shape[0])
        self.ui.spinBox_posX.setRange(0, self.image_vis.shape[1])
        self.ui.spinBox_posY.setRange(0, self.image_vis.shape[2])

        self.update_pannel(called_by="add_image")

        if type == "art":
            self.image_art = self.image_vis
            self.ui.lineEdit_image_art_path.setText(os.path.basename(nii_file_path))
            self.image_art_path = nii_file_path
            self.ui.radioButton_image_art.setChecked(True)
            
        elif type == "ven":
            self.image_ven = self.image_vis
            self.ui.lineEdit_image_ven_path.setText(os.path.basename(nii_file_path))
            self.image_ven_path = nii_file_path
            self.ui.radioButton_image_ven.setChecked(True)

        window_name = (f"ART: [{os.path.basename(self.image_art_path) if self.image_art_path else '...'}]  "  
                       f"VEN: [{os.path.basename(self.image_ven_path) if self.image_ven_path else '...'}]")
        self.setWindowTitle(window_name)

        self.ui.radioButton_1.setChecked(True)
        
        log_info(f"画布已更新", type="info", log_func=self.update_logger)

        if self.window is None:
            self.window = self.image_vis.range  # 默认设置视窗为图像的最值
            self.ui.spinBox_win_pos.setValue((self.window[0] + self.window[1]) // 2)
            self.ui.spinBox_win_width.setValue(self.window[1] - self.window[0])
            self.ui.spinBox_win_min.setValue(self.window[0])
            self.ui.spinBox_win_max.setValue(self.window[1])

    def load_seg(self, nii_file_path=None):
        """
        加载分割掩码，如果有 nii_file_path，则载入该图像；否则提供路径选择框
        注意：为了保障安全，必须先载入动脉和静脉图像
        """
        if self.image_art is None or self.image_ven is None:
            log_info(f"请先载入动脉和静脉图像", type="error", log_func=self.update_logger)
            return
        
        # 即时检测路径的存在
        if not os.path.exists(self.default_label_dir):
            self.default_label_dir = ""
        
        if nii_file_path is None:
            nii_file_path = select_nii_file(self, directory=self.default_label_dir)
            log_info(f"正在读取分割文件: {nii_file_path}", type="info", log_func=self.update_logger)

            if nii_file_path:
                self.default_label_dir = os.path.dirname(nii_file_path)
        
        try:
            self.label_vis = NII_3D_Label(nii_file_path)
            self.label_seg = self.label_vis
            self.label_seg_path = nii_file_path
        except Exception as e:
            log_info(f"分割文件读取失败: {e}", type="error", log_func=self.update_logger)
            return
        log_info(f"分割文件读取成功", type="info", log_func=self.update_logger)

        self.update_pannel(called_by="add_label")

        self.ui.lineEdit_label_path.setText(os.path.basename(nii_file_path))

        self.ui.pushButton_calc_init.setEnabled(True)

        

    def update_pannel(self, called_by=""):
        """
        【核心逻辑函数】更新界面，在几乎任何图像界面更新时被调用
        """
        if not self.image_vis: return
        
        self.pos = self.image_vis.get_default_pos() if self.pos is None else self.pos
        
        # 在面板上更新所有光标位置信息
        self.ui.spinBox_posZ.setValue(self.pos[0])
        self.ui.spinBox_posX.setValue(self.pos[1])
        self.ui.spinBox_posY.setValue(self.pos[2])
        self.ui.label_slice_1.setText(f"{self.pos[0]} of {self.image_vis.shape[0]}")
        self.ui.label_slice_2.setText(f"{self.pos[1]} of {self.image_vis.shape[1]}")
        self.ui.label_slice_3.setText(f"{self.pos[2]} of {self.image_vis.shape[2]}")

        # if not called_by == "scroll_pos":
        #     self.ui.verticalScrollBar_1.setValue(int(self.pos[0] / self.image_n3.shape[0] * (self.ui.verticalScrollBar_1.maximum() - self.ui.verticalScrollBar_1.minimum())) + self.ui.verticalScrollBar_1.minimum())
        #     self.ui.verticalScrollBar_2.setValue(int(self.pos[1] / self.image_n3.shape[1] * (self.ui.verticalScrollBar_2.maximum() - self.ui.verticalScrollBar_2.minimum())) + self.ui.verticalScrollBar_2.minimum())
        #     self.ui.verticalScrollBar_3.setValue(int(self.pos[2] / self.image_n3.shape[2] * (self.ui.verticalScrollBar_3.maximum() - self.ui.verticalScrollBar_3.minimum())) + self.ui.verticalScrollBar_3.minimum())

        # 在面板上更新光标值的信息
        self.ui.lineEdit_gray_scale.setText(str(self.image_vis.get_pos_gray_scale(self.pos)))
        if self.image_vis.label is not None:
            self.ui.lineEdit_label_id.setText(str(self.image_vis.get_pos_label(self.pos)))

        # 更新图像，在图像中绘制坐标线
        image_z, image_x, image_y = self.image_vis.get_aspects(self.pos[0], self.pos[1], self.pos[2])
        
        qp2d_z, qp2d_x, qp2d_y = QPixmap_2D(image_z), QPixmap_2D(image_x), QPixmap_2D(image_y)

        if self.label_vis is not None:
            label_z, label_x, label_y = self.label_vis.get_aspects(self.pos[0], self.pos[1], self.pos[2])
            qp2d_z.cover_label(label_z, opacity=self.opacity, label_color_map=self.seg_color_map)
            qp2d_x.cover_label(label_x, opacity=self.opacity, label_color_map=self.seg_color_map)
            qp2d_y.cover_label(label_y, opacity=self.opacity, label_color_map=self.seg_color_map)


        qp2d_z.cover_axis(self.pos[1], self.pos[2], line_color=self.axis_line_color, 
                          line_width=self.axis_line_width, line_style=self.axis_line_style)
        qp2d_x.cover_axis(self.pos[0], self.pos[2], line_color=self.axis_line_color, 
                          line_width=self.axis_line_width, line_style=self.axis_line_style)
        qp2d_y.cover_axis(self.pos[0], self.pos[1], line_color=self.axis_line_color, 
                          line_width=self.axis_line_width, line_style=self.axis_line_style)

        self.ui.label_image_1.setPixmap(qp2d_z.get_pixmap())
        self.ui.label_image_2.setPixmap(qp2d_x.get_pixmap())
        self.ui.label_image_3.setPixmap(qp2d_y.get_pixmap())
    
    def update_feat(self):
        """计算特征，仅会被更新按钮调用"""
        assert self.calc_hugging is not None
        assert self.calc_thin_art is not None
        assert self.calc_thin_ven is not None

        # 获取当前所指对象
        object_id = self.label_seg.get_pos_label(self.pos)
        self.ui.label_object_and_pos.setText(f"当前：{CT_ObJ_MAP.get(object_id, '其他')} 位于 {self.pos}")

        image = self.image_vis.image

        """计算包绕和狭窄特征"""
        if object_id in [CT_ART_ID, CT_VEN_ID]:
            data_hugging = self.calc_hugging.get_hugging_2D(self.pos, tum_effect=2.5, edge_width=1.1)
            if data_hugging:
                vss_id = data_hugging['vss_id']

                table_data = make_asp_data(data_hugging, keys_map=[
                    ("area", "面积"), ("perimeter", "周长"), ("circularity", "圆度"), ("contact_len", "接触长度"), 
                    ("hugging_ratio", "包绕程度"), ("hugging_angle", "包绕角度")])
                setup_table(self.ui.tableWidget_hug, table_data, 
                            headers=["特征名称", "View Z", "View X", "View Y"])
                
            if vss_id == CT_ART_ID: data_thin = self.calc_thin_art.get_thin_feat_by_pos(self.pos)
            elif vss_id == CT_VEN_ID: data_thin = self.calc_thin_ven.get_thin_feat_by_pos(self.pos)
            if data_thin:
                table_data = make_ova_data(data_thin, keys_map=[
                    ("edg_len", "段落长度"), ("edg_tum_dist", "段落-肿瘤距离"), ("vss_tum_dist", "血管-肿瘤距离"), 
                    ("Rmin", "R min"), ("Rmax", "R max"), ("Rmean", "R mean"), ("Rmid", "R mid"), 
                    ("Rstd", "R std"), ("Rrange", "R range"), 
                    ("Dmin", "D min"), ("Dmax", "D max"), ("Dmean", "D mean"), ("Dmid", "D mid"), 
                    ("Dstd", "D std"), ("Drange", "D range")])
                setup_table(self.ui.tableWidget_thin, table_data, headers=["特征名称", "特征值"])
        else:
            self.ui.tableWidget_hug.hide()
            self.ui.tableWidget_thin.hide()

        """计算肿瘤形态学特征"""
        if object_id == CT_TUM_ID:
            # 这里无所谓用哪个 calc_thin，因为只涉及肿瘤自己，两个结果一样
            data_tum = self.calc_thin_art.get_tum_feat_by_pos(self.pos)
            if data_tum:
                table_data = make_ova_data(data_tum, keys_map=[
                    ("T_surface", "表面积"), ("T_volume", "体积"), ("T_sphere", "球形度"), ("T_compact", "紧凑性"),
                    ("T_maxD", "最大直径"), ("T_majorAxis", "主轴长度"), ("T_minorAxis", "次轴长度"), ("T_flat", "扁平度")])
                setup_table(self.ui.tableWidget_tum, table_data, headers=["特征名称", "特征值"])
        else:
            self.ui.tableWidget_tum.hide()
        
        """计算放射组学特征"""
        if object_id in [CT_ART_ID, CT_VEN_ID, CT_TUM_ID]:
            # 这里无所谓用哪个 calc_thin，因为只涉及肿瘤自己，两个结果一样
            if object_id in [CT_ART_ID, CT_TUM_ID]:
                data_thin = self.calc_thin_art.get_radiomics_features_by_pos(image, self.pos)
            elif object_id == CT_VEN_ID:
                data_thin = self.calc_thin_ven.get_radiomics_features_by_pos(image, self.pos)
            table_data = make_ova_data(data_thin, keys_map=[(k, k) for k in data_thin.keys()])
            setup_table(self.ui.tableWidget_radio, table_data, headers=["特征名称", "特征值"])
        else:
            self.ui.tableWidget_radio.hide()

    def reset_pannel(self):
        self.ui.label_image_1.clear()
        self.ui.label_image_2.clear()
        self.ui.label_image_3.clear()
        self.pos = None
        self.image_art, self.image_ven = None, None

        self.ui.lineEdit_image_path.setText("")
        self.ui.lineEdit_label_path.setText("")

    def get_pannel_id(self, sender):
        if sender == self.ui.label_image_1:
            return 1  # xy
        elif sender == self.ui.label_image_2:
            return 2  # zy
        elif sender == self.ui.label_image_3:
            return 3  # xz
        
    def get_scroll_bar_id(self, sender):
        if sender == self.ui.verticalScrollBar_1:
            return 1  # xy
        elif sender == self.ui.verticalScrollBar_2:
            return 2  # zy
        elif sender == self.ui.verticalScrollBar_3:
            return 3  # xz

    def update_pos_by_mouse(self, sender, x, y, act):
        pannel_id = self.get_pannel_id(sender)
        if pannel_id == 1:  # xy
            self.pos = [self.pos[0], int(y * self.image_vis.shape[1]), int(x * self.image_vis.shape[2])]
            self.ui.radioButton_1.setChecked(True)
        elif pannel_id == 2:  # xz
            self.pos = [int(y * self.image_vis.shape[0]), self.pos[1], int(x * self.image_vis.shape[2])]
            self.ui.radioButton_2.setChecked(True)
        elif pannel_id == 3:  # zy
            self.pos = [int(y * self.image_vis.shape[0]), int(x * self.image_vis.shape[1]), self.pos[2]]
            self.ui.radioButton_3.setChecked(True)
        self.pos = self.get_safe_pos(self.pos)
        
        self.update_pannel(called_by="update_pos_by_mouse")

    def get_safe_pos(self, pos):
        pos = [max(0, min(pos[0], self.image_vis.shape[0] - 1)),
               max(0, min(pos[1], self.image_vis.shape[1] - 1)),
               max(0, min(pos[2], self.image_vis.shape[2] - 1))]
        return pos

    def update_logger(self, message, color="black"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        html = (
            f'<p style="color:{color}; margin:2px 0; font-family: \'Microsoft YaHei\', sans-serif; '
            f'font-size: 10pt;"><strong>{timestamp}</strong> | {message}</p>'
        )
        self.ui.textEdit_logger.append(html)
        self.ui.textEdit_logger.verticalScrollBar().setValue(
            self.ui.textEdit_logger.verticalScrollBar().maximum())

        # 删除超出 UI_MAX_LOG_LINES 的最旧日志行
        doc = self.ui.textEdit_logger.document()
        if doc.blockCount() > UI_MAX_LOG_LINES:
            cursor = self.ui.textEdit_logger.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)  # 移到开头
            cursor.select(cursor.SelectionType.BlockUnderCursor)  # 选中第一段（<p>...</p>）
            cursor.removeSelectedText()
            if not cursor.atEnd():  # 删除后可能留下空行，再删一个字符（换行符）
                cursor.deleteChar()

        # 自动滚动到底部
        vsb = self.ui.textEdit_logger.verticalScrollBar()
        vsb.setValue(vsb.maximum())

    def start_loading(self):
        self.loading_spinner.start()

    def stop_loading(self):
        self.loading_spinner.stop()

    # endregion

def main():
    setup_logger(log_file=r"log\logger.log", level=logging.INFO)
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(r"resources\icon.jpg"))
    window = MainWindow()
    window.setWindowTitle("ZTY's Viewer")
    # app.setStyleSheet(qdarkstyle.load_stylesheet_pyqt5())
    # app.setStyleSheet(qdarkstyle.load_stylesheet(qt_api='pyqt5', palette=LightPalette()))
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()