from PyQt6.QtWidgets import QLabel
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QWheelEvent


class ClickLabel(QLabel):
    # 定义点击信号
    clicked = pyqtSignal(float, float)  # 发送相对坐标 (x, y)，范围 0.0-1.0
    raw_clicked = pyqtSignal(int, int)  # 发送原始像素坐标 (x, y)
    
    # 定义拖拽信号
    drag_started = pyqtSignal(float, float)  # 拖拽开始的相对坐标
    drag_moved = pyqtSignal(float, float)   # 拖拽过程中的相对坐标
    drag_ended = pyqtSignal(float, float)   # 拖拽结束的相对坐标
    raw_drag_moved = pyqtSignal(int, int)   # 拖拽过程中的原始坐标

    # 定义滚轮信号
    wheel_up = pyqtSignal()     # 滚轮向上滚动
    wheel_down = pyqtSignal()   # 滚轮向下滚动

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScaledContents(True)  # 设置内容缩放
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)  # 居中对齐
        self.setMouseTracking(True)  # 启用鼠标追踪，即使没有按下鼠标也能追踪
        
        self._dragging = False  # 标记是否正在拖拽
        self._last_mouse_pos = None  # 记录鼠标最后位置

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # 获取标签尺寸
            label_width = self.width()
            label_height = self.height()
            
            # 获取点击位置
            click_x = event.position().x()
            click_y = event.position().y()
            
            # 计算相对坐标 (0.0-1.0)
            if label_width > 0 and label_height > 0:
                relative_x = click_x / label_width
                relative_y = click_y / label_height
                
                # 开始拖拽
                self._dragging = True
                self._last_mouse_pos = (click_x, click_y)
                
                # 发射点击信号
                self.clicked.emit(relative_x, relative_y)
                self.raw_clicked.emit(int(click_x), int(click_y))
                
                # 发射拖拽开始信号
                self.drag_started.emit(relative_x, relative_y)
        
        # 调用父类方法以保持原有行为
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        # 获取标签尺寸
        label_width = self.width()
        label_height = self.height()
        
        # 获取当前位置
        current_x = event.position().x()
        current_y = event.position().y()
        
        # 计算相对坐标
        if label_width > 0 and label_height > 0:
            relative_x = current_x / label_width
            relative_y = current_y / label_height
            
            # 如果正在拖拽，发射拖拽移动信号
            if self._dragging:
                self.drag_moved.emit(relative_x, relative_y)
                self.raw_drag_moved.emit(int(current_x), int(current_y))
        
        # 调用父类方法
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # 获取标签尺寸
            label_width = self.width()
            label_height = self.height()
            
            # 获取释放位置
            release_x = event.position().x()
            release_y = event.position().y()
            
            # 计算相对坐标
            if label_width > 0 and label_height > 0:
                relative_x = release_x / label_width
                relative_y = release_y / label_height
                
                # 结束拖拽
                self._dragging = False
                
                # 发射拖拽结束信号
                self.drag_ended.emit(relative_x, relative_y)
        
        # 调用父类方法
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event: QWheelEvent):
        # 获取滚轮滚动方向
        if event.angleDelta().y() > 0:
            self.wheel_up.emit()  # 向上滚动
        else:
            self.wheel_down.emit()  # 向下滚动
        
        # 阻止事件继续传播，避免影响父组件
        event.accept()

# from PyQt6.QtWidgets import QLabel
# from PyQt6.QtCore import Qt, pyqtSignal
# from PyQt6.QtGui import QWheelEvent, QMouseEvent


# class ClickLabel(QLabel):
#     # 定义点击信号
#     clicked = pyqtSignal(float, float)  # 发送相对坐标 (x, y)，范围 0.0-1.0
#     raw_clicked = pyqtSignal(int, int)  # 发送原始像素坐标 (x, y)
    
#     # 定义拖拽信号
#     drag_started = pyqtSignal(float, float)  # 拖拽开始的相对坐标
#     drag_moved = pyqtSignal(float, float)   # 拖拽过程中的相对坐标
#     drag_ended = pyqtSignal(float, float)   # 拖拽结束的相对坐标
#     raw_drag_moved = pyqtSignal(int, int)   # 拖拽过程中的原始坐标

#     # 定义滚轮信号
#     wheel_up = pyqtSignal()     # 滚轮向上滚动
#     wheel_down = pyqtSignal()   # 滚轮向下滚动

#     # 定义鼠标进入/离开信号
#     mouse_entered = pyqtSignal()
#     mouse_left = pyqtSignal()

#     def __init__(self, parent=None):
#         super().__init__(parent)
#         self.setScaledContents(True)  # 设置内容缩放
#         self.setAlignment(Qt.AlignmentFlag.AlignCenter)  # 居中对齐
#         self.setMouseTracking(True)  # 启用鼠标追踪
#         self.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # 不获取焦点，避免干扰
        
#         self._dragging = False  # 标记是否正在拖拽
#         self._last_mouse_pos = None  # 记录鼠标最后位置
#         self._is_hovered = False  # 标记鼠标是否悬停

#     def enterEvent(self, event):
#         """鼠标进入事件"""
#         self._is_hovered = True
#         self.mouse_entered.emit()
#         super().enterEvent(event)

#     def leaveEvent(self, event):
#         """鼠标离开事件"""
#         self._is_hovered = False
#         self.mouse_left.emit()
#         super().leaveEvent(event)

#     def mousePressEvent(self, event):
#         if event.button() == Qt.MouseButton.LeftButton:
#             # 获取标签尺寸
#             label_width = self.width()
#             label_height = self.height()
            
#             # 获取点击位置
#             click_x = event.position().x()
#             click_y = event.position().y()
            
#             # 计算相对坐标 (0.0-1.0)
#             if label_width > 0 and label_height > 0:
#                 relative_x = click_x / label_width
#                 relative_y = click_y / label_height
                
#                 # 开始拖拽
#                 self._dragging = True
#                 self._last_mouse_pos = (click_x, click_y)
                
#                 # 发射点击信号
#                 self.clicked.emit(relative_x, relative_y)
#                 self.raw_clicked.emit(int(click_x), int(click_y))
                
#                 # 发射拖拽开始信号
#                 self.drag_started.emit(relative_x, relative_y)
        
#         # 调用父类方法以保持原有行为
#         super().mousePressEvent(event)

#     def mouseMoveEvent(self, event):
#         # 获取标签尺寸
#         label_width = self.width()
#         label_height = self.height()
        
#         # 获取当前位置
#         current_x = event.position().x()
#         current_y = event.position().y()
        
#         # 计算相对坐标
#         if label_width > 0 and label_height > 0:
#             relative_x = current_x / label_width
#             relative_y = current_y / label_height
            
#             # 如果正在拖拽，发射拖拽移动信号
#             if self._dragging:
#                 self.drag_moved.emit(relative_x, relative_y)
#                 self.raw_drag_moved.emit(int(current_x), int(current_y))
        
#         # 调用父类方法
#         super().mouseMoveEvent(event)

#     def mouseReleaseEvent(self, event):
#         if event.button() == Qt.MouseButton.LeftButton:
#             # 获取标签尺寸
#             label_width = self.width()
#             label_height = self.height()
            
#             # 获取释放位置
#             release_x = event.position().x()
#             release_y = event.position().y()
            
#             # 计算相对坐标
#             if label_width > 0 and label_height > 0:
#                 relative_x = release_x / label_width
#                 relative_y = release_y / label_height
                
#                 # 结束拖拽
#                 self._dragging = False
                
#                 # 发射拖拽结束信号
#                 self.drag_ended.emit(relative_x, relative_y)
        
#         # 调用父类方法
#         super().mouseReleaseEvent(event)

#     def wheelEvent(self, event: QWheelEvent):
#         """处理滚轮事件 - 只有鼠标悬停时才处理"""
#         if self._is_hovered:  # 只有鼠标悬停在该组件上时才处理滚轮事件
#             # 获取滚轮滚动方向
#             if event.angleDelta().y() > 0:
#                 # 向上滚动
#                 self.wheel_up.emit()
#             else:
#                 # 向下滚动
#                 self.wheel_down.emit()
            
#             # 阻止事件继续传播，避免影响父组件
#             event.accept()
#         else:
#             # 如果鼠标不在该组件上，让事件继续传播
#             super().wheelEvent(event)