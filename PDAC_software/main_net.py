import os, sys
from datetime import datetime
import time
from utils.networks.connector import ServerConnector

LOCAL_STORAGE_ROOT = r"D:\Warkspaces\Coding\PDAC_software\Mandeville"
CONDA_ENV_NAME = "nnunet310"
REMOTE_SERVER_DIR = r"/root/workspaces/server"
TIMEOUT, INTERVAL = 30, 1

def get_time_stamp():
    timestamp = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{datetime.now().microsecond // 1000:03d}"
    return timestamp

def online_inference(connector, image_art_path, image_ven_path):
    try: 
        timestamp = get_time_stamp()
        time_stamped_art_filename = f"PDAC-{timestamp}-art.nii.gz"
        time_stamped_ven_filename = f"PDAC-{timestamp}-ven.nii.gz"
        time_stamped_seg_filename = f"PDAC-{timestamp}.nii.gz"
        connector.upload_file(local_path=image_art_path, 
                              remote_dir=connector.undone_dir, 
                              remote_filename=time_stamped_art_filename)
        connector.upload_file(local_path=image_ven_path, 
                              remote_dir=connector.undone_dir, 
                              remote_filename=time_stamped_ven_filename)
        command = ('python task_planner.py '
                   f'--art_name "{time_stamped_art_filename}" '
                   f'--ven_name "{time_stamped_ven_filename}" '
                   f'--seg_name "{time_stamped_seg_filename}" ')
        connector.execute_command(command, timeout=None, working_dir=REMOTE_SERVER_DIR, 
                                  conda_env=CONDA_ENV_NAME)
        tries = 0
        while not connector.file_exists(connector.done_dir, time_stamped_seg_filename):
            time.sleep(INTERVAL)
            tries += 1
            if tries > TIMEOUT:
                break
            print(f"Waiting for {time_stamped_seg_filename} to be ready ({tries}/{TIMEOUT})...")
        status = connector.download_file(connector.done_dir, 
                                         remote_filename=time_stamped_seg_filename, 
                                         local_path=os.path.join(LOCAL_STORAGE_ROOT, 
                                                                 time_stamped_seg_filename))
        return status
    except Exception as e:
        print(e)
        return False

if __name__ == "__main__":
    image_art_path = r"D:\Warkspaces\Datasets\PDAC-Origin\nnUNet_raw\Dataset078_PDAC\imagesTr\PDAC_00_0000.nii.gz"
    image_ven_path = r"D:\Warkspaces\Datasets\PDAC-Origin\nnUNet_raw\Dataset078_PDAC\imagesTr\PDAC_00_0001.nii.gz"
    
    with ServerConnector() as connector:
        status = online_inference(connector, image_art_path, image_ven_path)
        