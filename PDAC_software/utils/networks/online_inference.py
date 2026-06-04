import logging
import os, sys
from datetime import datetime
import time
from .connector import ServerConnector

TIMEOUT, INTERVAL = 240, 1

def get_time_stamp():
    timestamp = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{datetime.now().microsecond // 1000:03d}"
    return timestamp

def online_inference(connector, image_art_path, image_ven_path, 
                     ol_conda_env_name, ol_server_dir,
                     save_dir, save_filename=None):
    os.makedirs(os.path.dirname(save_dir), exist_ok=True)
    try: 
        timestamp = get_time_stamp()
        time_stamped_art_filename = f"PDAC-{timestamp}-art.nii.gz"
        time_stamped_ven_filename = f"PDAC-{timestamp}-ven.nii.gz"
        time_stamped_seg_filename = f"PDAC-{timestamp}.nii.gz"

        logging.info(f"正在将文件 {image_art_path} 上传为  {time_stamped_art_filename} ...")
        connector.upload_file(local_path=image_art_path, 
                              remote_dir=connector.undone_dir, 
                              remote_filename=time_stamped_art_filename)
        
        logging.info(f"正在将文件 {image_ven_path} 上传为  {time_stamped_ven_filename} ...")
        connector.upload_file(local_path=image_ven_path, 
                              remote_dir=connector.undone_dir, 
                              remote_filename=time_stamped_ven_filename)
        command = ('python task_planner.py '
                   f'--art_name "{time_stamped_art_filename}" '
                   f'--ven_name "{time_stamped_ven_filename}" '
                   f'--seg_name "{time_stamped_seg_filename}" ')
        
        logging.info(f"正在执行命令 {command} ...")
        connector.execute_command(command, timeout=None, working_dir=ol_server_dir, 
                                  conda_env=ol_conda_env_name)
        tries = 0
        while not connector.file_exists(connector.done_dir, time_stamped_seg_filename):
            time.sleep(INTERVAL)
            tries += 1
            if tries > TIMEOUT:
                break
            logging.info(f"正在等待文件 {time_stamped_seg_filename} 就绪 ({tries}/{TIMEOUT})...")
        
        save_path = os.path.join(save_dir, save_filename if save_filename else os.path.basename(image_art_path))
        status = connector.download_file(connector.done_dir, 
                                         remote_filename=time_stamped_seg_filename, 
                                         local_path=save_path)
        return status, save_path
    except Exception as e:
        logging.error(e)
        return False, None

if __name__ == "__main__":
    image_art_path = r"D:\Warkspaces\Datasets\PDAC-Origin\nnUNet_raw\Dataset078_PDAC\imagesTr\PDAC_00_0000.nii.gz"
    image_ven_path = r"D:\Warkspaces\Datasets\PDAC-Origin\nnUNet_raw\Dataset078_PDAC\imagesTr\PDAC_00_0001.nii.gz"
    
    with ServerConnector() as connector:
        status = online_inference(connector, image_art_path, image_ven_path)
        