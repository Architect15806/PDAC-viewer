import numpy as np
import SimpleITK as sitk
from PyQt6.QtGui import QImage, QPixmap, QPainter, QPen
from PyQt6.QtCore import Qt
from ..constants import UI_SEG_COLOR_MAP

class NII_3D_Image:
    def __init__(self, filepath, win=None):
        raw_data = self.__class__.read_nii(filepath)
        self.image = raw_data['image'].astype(np.float32)[::-1, ::-1, :]
        self.spacing, self.origin, self.direction = raw_data['spacing'], raw_data['origin'], raw_data['direction']
        
        self.label = None
        
        self.window = win
        self.shape = self.image.shape
        self.range = int(np.min(self.image)), int(np.max(self.image))
        self.update_windowed_image()

    def update_windowed_image(self):
        if self.window is None:
            self.window = np.min(self.image), np.max(self.image)
        self.image_w = np.clip(self.image, self.window[0], self.window[1])
        self.image_w = ((self.image_w - self.window[0]) / (self.window[1] - self.window[0]) * 255.0)
        self.image_w = self.image_w.astype(np.uint8).clip(0, 255)

    def get_image_aspects(self, z, x, y):
        assert 0 <= z < self.shape[0], "z坐标越界"
        assert 0 <= x < self.shape[1], "x坐标越界"
        assert 0 <= y < self.shape[2], "y坐标越界"
        asp_xy = self.image_w[z, :, :]
        asp_zy = self.image_w[:, x, :]
        asp_xz = self.image_w[:, :, y]
        return asp_xy, asp_zy, asp_xz
    
    def get_label_aspects(self, z, x, y):
        if self.label is None: 
            return None, None, None
        assert 0 <= z < self.shape[0], "z坐标越界"
        assert 0 <= x < self.shape[1], "x坐标越界"
        assert 0 <= y < self.shape[2], "y坐标越界"
        asp_xy = self.label[z, :, :]
        asp_zy = self.label[:, x, :]
        asp_xz = self.label[:, :, y]
        return asp_xy, asp_zy, asp_xz

    def get_qpixmap(self, pos, 
                    paint_label=False, label_opacity=0.3, label_color_map=None,
                    paint_axis=True, line_color=Qt.GlobalColor.blue, 
                    line_width=1, line_style=Qt.PenStyle.DashLine):
        """
        获取带坐标线的QPixmap
        """
        z, x, y = pos
        asp_image_xy, asp_image_zy, asp_image_xz = self.get_image_aspects(z, x, y)
        if paint_label:
            asp_label_xy, asp_label_zy, asp_label_xz = self.get_label_aspects(z, x, y)
        else:
            asp_label_xy, asp_label_zy, asp_label_xz = None, None, None
        
        # 转换为QPixmap并添加坐标线
        qpixmap_xy = self.__class__.np_to_qpixmap(asp_image_xy, 
                                                  label_array=asp_label_xy, 
                                                  label_opacity=label_opacity, 
                                                  label_color_map=label_color_map,
                                                  paint_axis=paint_axis,
                                                  line_x=y, line_y=x, 
                                                  max_x=self.shape[2], 
                                                  max_y=self.shape[1], 
                                                  line_color=line_color, 
                                                  line_width=line_width, 
                                                  line_style=line_style)
        qpixmap_zy = self.__class__.np_to_qpixmap(asp_image_zy, 
                                                  label_array=asp_label_zy, 
                                                  label_opacity=label_opacity, 
                                                  label_color_map=label_color_map,
                                                  paint_axis=paint_axis,
                                                  line_x=y, line_y=z, 
                                                  max_x=self.shape[2], 
                                                  max_y=self.shape[0], 
                                                  line_color=line_color, 
                                                  line_width=line_width, 
                                                  line_style=line_style)
        qpixmap_xz = self.__class__.np_to_qpixmap(asp_image_xz, 
                                                  label_array=asp_label_xz, 
                                                  label_opacity=label_opacity, 
                                                  label_color_map=label_color_map,
                                                  paint_axis=paint_axis,
                                                  line_x=x, line_y=z, 
                                                  max_x=self.shape[1], 
                                                  max_y=self.shape[0], 
                                                  line_color=line_color, 
                                                  line_width=line_width, 
                                                  line_style=line_style)
        
        return qpixmap_xy, qpixmap_zy, qpixmap_xz

    def get_default_pos(self):
        return [self.shape[0] // 2, self.shape[1] // 2, self.shape[2] // 2]
    
    def add_label(self, file_path):
        label = self.__class__.read_nii(file_path)

        assert label['array_shape'] == self.shape, "标签图像的形状与原始图像不一致"
        assert label['direction'] == self.direction, "标签图像的坐标系与原始图像不一致"
        assert label['spacing'] == self.spacing, "标签图像的分辨率与原始图像不一致"
        assert label['origin'] == self.origin, "标签图像的原点与原始图像不一致"

        self.label = label['image'][::-1, ::-1, :]

    def get_pos_gray_scale(self, pos):
        return int(self.image[pos[0], pos[1], pos[2]])
    
    def get_pos_label(self, pos):
        return None if self.label is None else self.label[pos[0], pos[1], pos[2]]

    @staticmethod
    def read_nii(filepath):
        img = sitk.ReadImage(filepath)
        image_data =sitk.GetArrayFromImage(img)
        return {
            'image': sitk.GetArrayFromImage(img),
            'spacing': img.GetSpacing(),
            'origin': img.GetOrigin(),
            'direction': img.GetDirection(),
            'array_shape': image_data.shape
        }
    
    @staticmethod
    def save_nii(image_array, filepath, spacing, origin, direction):
        assert image_array.ndim not in (2, 3), f"仅支持 2D 或 3D 图像数组，但当前维度为: {image_array.ndim}"
        img = sitk.GetImageFromArray(image_array)
        img.SetSpacing(spacing)
        img.SetOrigin(origin)
        img.SetDirection(direction)
        sitk.WriteImage(img, filepath)
    
    @staticmethod
    def np_to_qpixmap(image_array, 
                      label_array=None, label_opacity=0.3, label_color_map=UI_SEG_COLOR_MAP,
                      paint_axis=True, line_x=None, line_y=None, max_x=None, max_y=None, 
                      line_color=Qt.GlobalColor.blue, line_width=1, line_style=Qt.PenStyle.DashLine):
        assert len(image_array.shape) == 2, "仅支持 2D 数组"
        height, width = image_array.shape

        ## Step 1: 绘制图像
        if image_array.dtype != np.uint8:
            image_array = image_array.astype(np.uint8)
        
        bytes_per_line = width
        q_image = QImage(image_array.tobytes(), width, height, bytes_per_line,
                         QImage.Format.Format_Grayscale8)
        
        # 创建QPixmap
        pixmap = QPixmap.fromImage(q_image)

        ## Step 2: 覆盖分割掩码
        if label_array is not None:
            if label_array.dtype != np.uint8:
                label_array = label_array.astype(np.uint8)

            label_rgba = np.zeros((height, width, 4), dtype=np.uint8)
        
            # 为每个标签值设置颜色
            for label_value, color_rgb in label_color_map.items():
                mask = (label_array == label_value)
                label_rgba[mask] = color_rgb + [int(label_opacity * 255)]
            
            # 创建QImage并绘制到pixmap上
            if np.any(label_rgba[:, :, 3] > 0):  # 如果有任何非透明像素
                overlay_qimage = QImage(label_rgba.tobytes(), width, height, 
                                        width * 4, QImage.Format.Format_RGBA8888)
                
                painter = QPainter(pixmap)
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
                painter.drawImage(0, 0, overlay_qimage)
                painter.end()


        ## Step 3: 绘制坐标线
        if paint_axis:
            painter = QPainter(pixmap)  # 使用QPainter在pixmap上绘制坐标线
            pen = QPen(line_color, line_width, line_style)  # 创建画笔
            painter.setPen(pen)
            
            # 计算坐标线在当前图像上的实际位置
            if width > 0 and max_x > 0:
                x_pos = int(line_x * width / max_x)
                if 0 <= x_pos < width:
                    painter.drawLine(x_pos, 0, x_pos, height)
            if height > 0 and max_y > 0:
                y_pos = int(line_y * height / max_y)
                if 0 <= y_pos < height:
                    painter.drawLine(0, y_pos, width, y_pos)
            
            painter.end()
        
        return pixmap