import copy
import numpy as np
import SimpleITK as sitk

class NII_3D_Basic:
    """
    这一系列的图像存储类仅用于展示，不涉及图像处理算法
    """
    INT_TYPE, FLOAT_TYPE = np.int32, np.float32

    def check_pos(self, z, x, y):
        assert 0 <= z < self.shape[0], f"z 坐标越界: {z} 不在 [0, {self.shape[0]}) 范围内"
        assert 0 <= x < self.shape[1], f"x 坐标越界: {x} 不在 [0, {self.shape[1]}) 范围内"
        assert 0 <= y < self.shape[2], f"y 坐标越界: {y} 不在 [0, {self.shape[2]}) 范围内"
    
    def get_aspects(self, z, x, y):
        """
        获取三轴面图像：传入坐标 (z, x, y)，返回三个轴面图像
        注意：子类必须含有 self.image_vis, self.shape 属性
        """
        self.check_pos(z, x, y)
        asp_z, asp_x, asp_y = self.image_vis[z, :, :], self.image_vis[:, x, :], self.image_vis[:, :, y]
        return asp_z, asp_x, asp_y

    def get_default_pos(self):
        return [self.shape[0] // 2, self.shape[1] // 2, self.shape[2] // 2]
    
    @staticmethod
    def visual_transform(image):
        assert len(image.shape) == 3, "仅支持 3D 图像数组"
        return image[::-1, ::-1, :]

    @classmethod
    def read_nii(cls, filepath):
        img = sitk.ReadImage(filepath)
        image_data =sitk.GetArrayFromImage(img)
        return {
            'image': sitk.GetArrayFromImage(img),
            'spacing': img.GetSpacing(),
            'origin': img.GetOrigin(),
            'direction': img.GetDirection(),
            'array_shape': image_data.shape
        }
    
    @classmethod
    def save_nii(cls, image_array, filepath, spacing, origin, direction):
        assert image_array.ndim not in (2, 3), f"仅支持 2D 或 3D 图像数组，但当前维度为: {image_array.ndim}"
        img = sitk.GetImageFromArray(image_array)
        img.SetSpacing(spacing)
        img.SetOrigin(origin)
        img.SetDirection(direction)
        sitk.WriteImage(img, filepath)

    def __copy__(self):
        """浅拷贝：按需创建新实例并浅拷贝属性（numpy 数组仍共享内存）"""
        cls = self.__class__
        new = cls.__new__(cls)
        # 逐属性浅拷贝（可根据类实际属性调整）
        for k, v in self.__dict__.items():
            setattr(new, k, copy.copy(v))
        return new

    def __deepcopy__(self, memo):
        """深拷贝：确保 numpy 数组被真正复制"""
        cls = self.__class__
        new = cls.__new__(cls)
        memo[id(self)] = new
        for k, v in self.__dict__.items():
            if isinstance(v, np.ndarray):
                # numpy 数组使用 np.copy 保证独立内存
                setattr(new, k, np.copy(v))
            else:
                setattr(new, k, copy.deepcopy(v, memo))
        return new

class NII_3D_Image(NII_3D_Basic):
    def __init__(self, filepath, win=None):
        raw_data = self.read_nii(filepath)
        self.image = self.visual_transform(raw_data['image']).astype(self.FLOAT_TYPE)  # 调整视觉维度顺序
        self.spacing, self.origin, self.direction = raw_data['spacing'], raw_data['origin'], raw_data['direction']
        self.shape = self.image.shape
        self.range = int(np.min(self.image)), int(np.max(self.image))
        self.update_win(win)

        self.label = None
        
    def update_win(self, win=None):
        if win is None:
            self.win = np.min(self.image), np.max(self.image)
        else:
            self.win = win
        self.image_vis = np.clip(self.image, self.win[0], self.win[1])
        self.image_vis = ((self.image_vis - self.win[0]) / (self.win[1] - self.win[0]) * 255.0)
        self.image_vis = self.image_vis.astype(np.uint8).clip(0, 255)

    def get_pos_gray_scale(self, pos):
        return int(self.image[pos[0], pos[1], pos[2]])  # 注意：这里是原始图像值，并不是加了视窗后的值
    
    

class NII_3D_Label(NII_3D_Basic):
    def __init__(self, filepath):
        raw_data = self.__class__.read_nii(filepath)
        self.image = self.visual_transform(raw_data['image']).astype(self.FLOAT_TYPE)  # 调整视觉维度顺序
        self.spacing, self.origin, self.direction = raw_data['spacing'], raw_data['origin'], raw_data['direction']
        self.shape = self.image.shape
        self.id_list = list(np.unique(self.image))
        self.image_vis = self.image

    def get_pos_label(self, pos):
        return self.image_vis[pos[0], pos[1], pos[2]]
    
    def set_image(self, image_array, visual_trans=False, spacing=None, origin=None, direction=None):
        assert image_array.shape == self.shape, "新的图像尺寸必须与之前一致"

        # 如果已经经过了视觉转换（数据来源于软件内部），则切记不要再转换；否则（数据来源于文件），则需要转换
        if visual_trans:
            self.image = self.visual_transform(image_array).astype(self.FLOAT_TYPE)
        else:
            self.image = image_array.astype(self.FLOAT_TYPE)
        self.spacing = spacing if spacing is not None else self.spacing
        self.origin = origin if origin is not None else self.origin
        self.direction = direction if direction is not None else self.direction
        self.id_list = list(np.unique(self.image))
        self.image_vis = self.image