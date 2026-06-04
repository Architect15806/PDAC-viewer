import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PDAC_tools.nii_storage import NII_3D_Image as N3img
from PDAC_tools.file_manager import copy_file

if __name__ == "__main__":
    data_dir = r"D:\Warkspaces\Datasets\PDAC-Origin\filtered"
    image_name = "artery.nii.gz"
    # image_name = "vein.nii.gz"
    label_name = "label.nii.gz"

    data_typewise_dir = r"D:\Warkspaces\Datasets\PDAC-Origin\filtered_typewise"

    image_save_dir = os.path.join(data_typewise_dir, "image")
    label_save_dir = os.path.join(data_typewise_dir, "label")
    os.makedirs(image_save_dir, exist_ok=True)
    os.makedirs(label_save_dir, exist_ok=True)

    for case_name in os.listdir(data_dir):
        image_path = os.path.join(data_dir, case_name, image_name)
        label_path = os.path.join(data_dir, case_name, label_name)
        image_save_path = os.path.join(image_save_dir, f"{case_name}_image.nii.gz")
        label_save_path = os.path.join(label_save_dir, f"{case_name}_label.nii.gz")

        copy_file(image_path, image_save_path)
        copy_file(label_path, label_save_path)


        
