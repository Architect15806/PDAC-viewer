import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PDAC_tools.nii_storage import NII_3D_Image as N3img
from PDAC_tools.file_manager import extract_id, copy_file

def get_same_shape_list(label_dir, label_prefix, label_suffix, image_dir, image_prefix, image_suffix):
    same_list = []

    for label_name in os.listdir(label_dir):
        label_path = os.path.join(label_dir, label_name)
        case_id = extract_id(label_name, prefix=label_prefix, suffix=label_suffix)
        image_name = f"{image_prefix}{case_id}{image_suffix}"
        image_path = os.path.join(image_dir, image_name)

        if not os.path.exists(image_path):
            continue

        label_n3i = N3img.read_nii(label_path)
        image_n3i = N3img.read_nii(image_path)
        if label_n3i.shape == image_n3i.shape:
            same_list.append(case_id)
    
    same_list.sort()
    return same_list

if __name__ == "__main__":
    label_dir = r"D:\Warkspaces\Datasets\PDAC-Origin\labels"
    label_prefix, label_suffix = "", "_pre.nii.gz"
    art_image_dir = r"D:\Warkspaces\Datasets\PDAC-Origin\segmation-2025\cropped_art55_nii"
    art_prefix, art_suffix = "art55_", ".nii.gz"
    ven_image_dir = r"D:\Warkspaces\Datasets\PDAC-Origin\segmation-2025\registered_ven_nii"
    ven_prefix, ven_suffix = "regven_", ".nii.gz"
    # r"D:\Warkspaces\Datasets\PDAC-Origin\segmation-2025\registered_ven_seg"
    # r"D:\Warkspaces\Datasets\PDAC-Origin\segmation-2025\ven-nii-update"

    target_dir = r"D:\Warkspaces\Datasets\PDAC-Origin\filtered"

    art_same_list = get_same_shape_list(label_dir, label_prefix, label_suffix, 
                                        art_image_dir, art_prefix, art_suffix)

    ven_same_list = get_same_shape_list(label_dir, label_prefix, label_suffix, 
                                        ven_image_dir, ven_prefix, ven_suffix)

    same_list = []
    for case_id in art_same_list:
        if case_id in ven_same_list:
            same_list.append(case_id)
    
    for case_id in same_list:
        case_dir = os.path.join(target_dir, f"case_{case_id}")
        os.makedirs(case_dir, exist_ok=True)
        copy_file(os.path.join(art_image_dir, f"{art_prefix}{case_id}{art_suffix}"),
                  os.path.join(case_dir, "artery.nii.gz"))
        copy_file(os.path.join(ven_image_dir, f"{ven_prefix}{case_id}{ven_suffix}"),
                  os.path.join(case_dir, "vein.nii.gz"))
        copy_file(os.path.join(label_dir, f"{label_prefix}{case_id}{label_suffix}"),
                  os.path.join(case_dir, "label.nii.gz"))