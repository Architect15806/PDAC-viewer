import os, sys
import numpy as np

from PDAC_tools.algo_basic import get_isotropic_sphere, morgh_dilation
from PDAC_tools.file_manager import save_json
from PDAC_tools.nii_storage import NII_3D_Image as N3img
from PDAC_tools.algo_thin import Calc_Thin
from PDAC_tools.algo_surrounding import Calc_Hugging

sys.path.append(r"D:\Warkspaces\Coding\CV-surrounding1113")
import toolkit_skeleton as tks  # type: ignore


if __name__ == '__main__':
    label_path = r"D:\Warkspaces\Datasets\PDAC-Origin\nnUNet_raw\Dataset078_PDAC\labelsTr\PDAC_00.nii.gz"
    label_n3i = N3img.read_nii(label_path)
    # calc_hugging = Calc_Hugging(label_n3i)
    # pos = (label_n3i.shape[0] // 2, label_n3i.shape[1] // 2, label_n3i.shape[2] // 2)
    # data_hugging_2D = calc_hugging.get_hugging_2D(pos, tum_effect=2.5, edge_width=1.5)
    # save_json(data_hugging_2D, r"temp.json")

    calc_thin = Calc_Thin(label_n3i, N3img.ART, N3img.TUM, print_log=False)
    skel_mask = calc_thin.getin_skel_mask()
    skel_mask_dil = morgh_dilation(skel_mask, iterations=2, structure=None)
    N3img.write_nii(label_n3i, 'test1.nii.gz', image_array=skel_mask_dil)

    skel_mask = calc_thin.getin_skel_ads_mat()
    skel_mask = np.where(skel_mask < 0, 0, skel_mask)
    N3img.write_nii(label_n3i, 'test2.nii.gz', image_array=skel_mask)

    # img_info = (label_n3i.direction, label_n3i.spacing, label_n3i.origin)
    # label_vss = np.where(label_n3i.get_image() == 1, 1, 0).astype(np.float32)
    # label_tum = np.where(label_n3i.get_image() == 2, 1, 0).astype(np.float32)
    # skeleton = tks.Skeleton(label_vss, label_tum, thin_degree=0.3, max_vessel_tumor_dist=1.5, max_min_radis_dist=2, 
    #                         related_range_bias=0.1, part_img=label_vss)  # 0923(plan for SMV, strict)
    
    # skeleton.process_artery_part()
    # N3img.write_nii(label_n3i, 'test.nii.gz', image_array=skeleton.part_graph)
    # exit(-1)

    # skeleton.process_thin_analysis()
    # not_found = True
    # coordinate_info = ""
    # thin_graph = np.zeros(label_n3i.shape)
    # for point in skeleton.thin_point_list:
    #     thin_graph[point.coordinate] = 7
    #     point_info = '[path ' + str(point.path_id) + ': ' + str(point.coordinate) + ' - ' + str(
    #         point.radius) + '] '
    #     coordinate_info += point_info
    #     coordinate_info += '\n'
    #     if not_found:
    #         not_found = False
    
    # print(coordinate_info)