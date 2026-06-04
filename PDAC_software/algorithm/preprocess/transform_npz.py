import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PDAC_tools.nii_storage import NII_3D_Image as N3img

if __name__ == "__main__":
    data_dir = r"D:\Warkspaces\Datasets\PDAC-Origin\filtered"
    image_name = "artery.nii.gz"
    # image_name = "vein.nii.gz"
    label_name = "label.nii.gz"

    npz_dir = r"D:\Warkspaces\Datasets\PDAC-Origin\filtered_npz"
    os.makedirs(npz_dir, exist_ok=True)

    for case_name in os.listdir(data_dir):
        image_path = os.path.join(data_dir, case_name, image_name)
        label_path = os.path.join(data_dir, case_name, label_name)
        save_path = os.path.join(npz_dir, f"{case_name}.npz")

        image_n3i = N3img.read_nii(image_path)
        label_n3i = N3img.read_nii(label_path)

        N3img.write_npz(image_n3i, label_n3i, save_path)


        
