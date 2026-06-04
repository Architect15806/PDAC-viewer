import numpy as np
import SimpleITK as sitk
from scipy import ndimage


class NII_3D_Image:

    ART, TUM, VEN, PAN = 1, 2, 3, 4
    INT_TYPE, FLOAT_TYPE = np.int32, np.float32
    PLACEHOLDER = np.inf


    def __init__(self, image, direction, spacing, origin):
        self.image = image
        # self.image should be like [z, x, y]
        self.direction = direction
        self.spacing = spacing
        self.origin = origin
        self.shape = self.image.shape

    def get_image(self):
        return self.image.copy()
    
    def update_image(self, new_image):
        self.image = new_image


    @classmethod
    def read_nii(cls, image_path):
        # read nii 3D data
        image_raw = sitk.ReadImage(image_path)
        direction = image_raw.GetDirection()
        spacing = image_raw.GetSpacing()
        origin = image_raw.GetOrigin()
        image_array = sitk.GetArrayFromImage(image_raw)
        image_array = cls.trans_dim(image_array)
        n3img = cls(image_array, direction, spacing, origin)
        return n3img

    @classmethod
    def write_nii(cls, n3img, save_path, image_array=None):
        # write nii 3D data
        if image_array is not None:
            image_array = image_array.astype(cls.INT_TYPE)
        else:
            image_array = n3img.image.astype(cls.INT_TYPE)
        image_array = cls.trans_dim(image_array)
        save_image = sitk.GetImageFromArray(image_array)
        save_image.SetSpacing(n3img.spacing)
        save_image.SetOrigin(n3img.origin)
        save_image.SetDirection(n3img.direction)
        sitk.WriteImage(save_image, save_path)
    
    @classmethod
    def write_npz(cls, n3_image, n3_label, save_path):
        # write npz data (with all information)
        assert save_path.endswith('.npz'), f'save_path should end with ".npz", but got "{save_path}"'
        assert n3_image.shape == n3_label.shape, f'n3_image.shape({n3_image.shape}) != n3_label.shape({n3_label.shape})'
        npz_data = {
            'imgs': cls.trans_dim(n3_image.image),
            'gts': cls.trans_dim(n3_label.image),
            'direction': n3_image.direction,
            'spacing': n3_image.spacing,
            'origin': n3_image.origin,
        }
        np.savez(save_path, **npz_data)

    @classmethod
    def trans_dim(cls, image_array):
        # 将数据方向翻译为可视化界面的样式，读取和保存时必须都使用一次
        return image_array[::-1, ::-1, :]
    