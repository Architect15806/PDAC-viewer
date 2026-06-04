import numpy as np
from PyQt6.QtGui import QImage, QPixmap, QPainter, QPen
from PyQt6.QtCore import Qt

class QPixmap_2D:
    """
        用于生成 2D 图像的 QPixmap，并支持覆盖分割掩码和绘制坐标线
        注意：这是一个一次性的类，生成后不可更改图像内容，若需更改请重新实例化
    """
    def __init__(self, image_array):
        assert len(image_array.shape) == 2, f"仅支持 2D 数组，但输入的 image_array 为 {image_array.shape}"
        self.height, self.width = image_array.shape
        # 注意：按照 numpy 数组的存储顺序，(height, width) 是正确的顺序，但 QImage 构造器中往往需要传入 (width, height)
        
        self.image_array = self.to_uint8(image_array)
        
        # 绘制图像，创建 QPixmap
        base_qimage = self.make_qimage(self.image_array, format=QImage.Format.Format_Grayscale8)
        self.pixmap = QPixmap.fromImage(base_qimage)

    def cover_label(self, label_array, opacity, label_color_map):
        """覆盖分割掩码"""
        assert len(label_array.shape) == 2, f"仅支持 2D 数组，但输入的 label_array 为 {label_array.shape}"
        assert opacity >= 0.0 and opacity <= 1.0, f"opacity 必须在 [0.0, 1.0] 范围内，但输入的 opacity 为 {opacity}"

        # 忽略全透明的情况
        if opacity == 0.0: return

        label_array = self.to_uint8(label_array)
        
        # 忽略没有标签的情况
        if np.sum(label_array) == 0: return

        label_rgba = np.zeros((self.height, self.width, 4), dtype=np.uint8)
    
        """ 根据 label_color_map 设置每个标签值的颜色
            label_color_map 必须是形如下的字典：
            UI_SEG_COLOR_MAP = {
                1: [255, 0, 0],      # 红色
                2: [0, 255, 0],      # 绿色
                3: [0, 0, 255],      # 蓝色
                4: [255, 165, 0],    # 橙色
                5: [0, 255, 255],    # 青色
                6: [128, 0, 128]     # 紫色
            }
            注意：若某个 label 中的值不在字典中，它将被忽略
        """
        for label_value in [int(i) for i in np.unique(label_array)]:
            if label_value <= 0: continue
            color_rgb = label_color_map[label_value]
            label_rgba[label_array == label_value] = color_rgb + [int(opacity * 255)]

        # for label_value, color_rgb in label_color_map.items():
        #     mask = (label_array == label_value)
        #     label_rgba[mask] = color_rgb + [int(opacity * 255)]
        
        # 创建覆盖的 QImage 并绘制到 pixmap 上
        coverage_qimage = self.make_qimage(label_rgba, format=QImage.Format.Format_RGBA8888)

        painter = QPainter(self.pixmap)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        painter.drawImage(0, 0, coverage_qimage)
        painter.end()

    def cover_axis(self, pos_h, pos_w, 
                   line_color=Qt.GlobalColor.blue, line_width=1, line_style=Qt.PenStyle.DashLine):
        """覆盖坐标线"""
        # 使用 QPainter 在 pixmap 上绘制坐标线
        painter = QPainter(self.pixmap)
        pen = QPen(line_color, line_width, line_style)  # 创建画笔
        painter.setPen(pen)
        
        # 计算坐标线在当前图像上的实际位置
        if 0 <= pos_h < self.height: painter.drawLine(0, pos_h, self.width, pos_h)
        if 0 <= pos_w < self.width: painter.drawLine(pos_w, 0, pos_w, self.height)
        
        painter.end()
    
    def get_pixmap(self):
        return self.pixmap
    
    @classmethod
    def make_qimage(cls, image_array, format):
        arr = np.ascontiguousarray(image_array, dtype=np.uint8)
        bytes_per_line = arr.strides[0]
        h, w = arr.shape[:2]  # 这里的宽度和高度的使用顺序是反的，适应 QImage 的要求
        return QImage(arr.data, w, h, bytes_per_line, format)

    @classmethod
    def to_uint8(cls, np_array):
        if np_array.dtype != np.uint8:
            np_array = np_array.astype(np.uint8)
        return np_array