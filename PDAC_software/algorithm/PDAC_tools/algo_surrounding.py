import numpy as np
from .nii_storage import NII_3D_Image as N3img
from .algo_basic import *

class Calc_Hugging:
    def __init__(self, label_n3i: N3img):
        self.label_n3i = label_n3i
        self.shape = self.label_n3i.shape

    @classmethod
    def init_by_path(cls, label_path):
        label_n3i = N3img.read_nii(label_path)
        return Calc_Hugging(label_n3i)

    def get_array_3D(self):
        # 这里的 axis 只是改变看的方向，一般情况不改变
        # 以此法获取的图像是副本，直接修改并不会改变原图像
        return self.label_n3i.get_image()
    
    def get_aspects(self, pos):
        z, x, y = pos
        label = self.get_array_3D()
        assert 0 <= z < self.shape[0], "z坐标越界"
        assert 0 <= x < self.shape[1], "x坐标越界"
        assert 0 <= y < self.shape[2], "y坐标越界"
        asp_z = label[z, :, :]
        asp_x = label[:, x, :]
        asp_y = label[:, :, y]
        return asp_z, asp_x, asp_y
    
    
    # 这样算不对，一个 pos 只关注一个孤岛
    def get_hugging_2D_(self, pos, tum_effect=2.5, edge_width=1.5):
        label_az, label_ax, label_ay = self.get_aspects(pos)

        hugging_dict = {}

        for label_asp, asp in zip([label_az, label_ax, label_ay], ["z", "x", "y"]):
            label_tum = np.where(label_asp == N3img.TUM, 1, 0)
            label_art = np.where(label_asp == N3img.ART, 1, 0)
            label_ven = np.where(label_asp == N3img.VEN, 1, 0)
            tum_emit = np.where(get_emit(label_tum) < tum_effect, 1, 0)

            asp_dict = {}
            for label_vss, vss in zip([label_art, label_ven], ["art", "ven"]):
                label_vss_isl, isl_num = get_islands(label_vss)

                vss_list = []
                for isl_id in range(1, isl_num + 1):
                    label_vss_isl = np.where(label_vss_isl == isl_id, 1, 0)
                    edge = get_edge(label_vss_isl, width=edge_width)
                    perimeter, area = np.sum(edge), np.sum(label_vss_isl)
                    circularity = 4 * np.pi * area / perimeter ** 2

                    contact = np.where(edge * tum_emit > 0, 1, 0)
                    contact_len = np.sum(contact)

                    hugging_ratio = contact_len / perimeter
                    hugging_angle = hugging_ratio * 360

                    isl_dict = {
                        # "isl_mask": label_vss_isl,
                        "area": int(area),
                        "perimeter": int(perimeter),
                        "circularity": float(circularity),
                        "contact_len": int(contact_len),
                        "hugging_ratio": float(hugging_ratio),
                        "hugging_angle": int(hugging_angle),
                    }
                    vss_list.append(isl_dict)
                asp_dict[vss] = vss_list
            hugging_dict[asp] = asp_dict
        return hugging_dict

    def get_hugging_2D(self, pos, tum_effect=2.5, edge_width=1.5):
        
        label = self.get_array_3D()
        label_value = label[pos[0], pos[1], pos[2]]
        if label_value == N3img.ART:
            vss_id, vss_name = N3img.ART, "Artery"
        elif label_value == N3img.VEN:
            vss_id, vss_name = N3img.VEN, "Vein"
        else:
            return None
        
        label_az, label_ax, label_ay = self.get_aspects(pos)

        hugging_dict = {
            "vss_id": vss_id,
            "vss_name": vss_name
        }

        for label_asp, asp in zip([label_az, label_ax, label_ay], ["z", "x", "y"]):
            label_tum = np.where(label_asp == N3img.TUM, 1, 0)
            label_vss = np.where(label_asp == vss_id, 1, 0)
            tum_emit = np.where(get_emit(label_tum) < tum_effect, 1, 0)

            if asp == "z":
                pos_2D = (pos[1], pos[2])
            elif asp == "x":
                pos_2D = (pos[0], pos[2])
            else:
                pos_2D = (pos[0], pos[1])
            label_vss_isls, isl_num = get_islands(label_vss)
            isl_id = label_vss_isls[pos_2D]
            label_vss_isl = np.where(label_vss_isls == isl_id, 1, 0)
            edge = get_edge(label_vss_isl, width=edge_width)
            perimeter, area = np.sum(edge), np.sum(label_vss_isl)
            circularity = 4 * np.pi * area / perimeter ** 2

            contact = np.where(edge * tum_emit > 0, 1, 0)
            contact_len = np.sum(contact)

            hugging_ratio = contact_len / perimeter
            hugging_angle = hugging_ratio * 360

            isl_dict = {
                # "isl_mask": label_vss_isl,
                "area": int(area),
                "perimeter": int(perimeter),
                "circularity": float(circularity),
                "contact_len": int(contact_len),
                "hugging_ratio": float(hugging_ratio),
                "hugging_angle": int(hugging_angle),
            }
            hugging_dict[asp] = isl_dict
        return hugging_dict
                    


