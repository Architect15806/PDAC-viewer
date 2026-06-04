import argparse
import json
import os
import time
from datetime import datetime   
from utils.producer import producer
from utils.constants import UNDONE_DIR

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--art_name', type=str, required=True)
    parser.add_argument('--ven_name', type=str, required=True)
    parser.add_argument('--seg_name', type=str, required=True)

    return parser.parse_args()

def check_image(image_name):
    image_path = os.path.join(UNDONE_DIR, image_name)
    assert os.path.exists(image_path), f"图片并 {image_name} 未上传于 {UNDONE_DIR}"

def get_time_stamp():
    timestamp = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{datetime.now().microsecond // 1000:03d}"
    return timestamp

if __name__ == '__main__':
    args = parse_args()
    check_image(args.art_name)
    check_image(args.ven_name)
    task_info = {
        "time_stamp": get_time_stamp(),
        "art_name": args.art_name,
        "ven_name": args.ven_name,
        "seg_name": args.seg_name,
    }
    task_info = json.dumps(task_info)
    # 调用一次生产者，提交一个任务到消息队列
    producer(task_info)