# /root/submit_task.py
import sys
import os
import time
from pathlib import Path

PENDING_DIR = Path("/root/tasks/pending")

def main():
    if len(sys.argv) != 2:
        print("用法: python3 submit_task.py <图像绝对路径>")
        sys.exit(1)
    
    image_path = sys.argv[1]
    
    if not os.path.isabs(image_path):
        print("错误: 请提供绝对路径！")
        sys.exit(1)
    
    if not os.path.exists(image_path):
        print(f"错误: 图像不存在: {image_path}")
        sys.exit(1)
    
    # 生成唯一任务文件名（时间戳+微秒）
    timestamp = int(time.time() * 1000000)
    task_file = PENDING_DIR / f"task_{timestamp}.txt"
    
    # 原子写入（先写临时文件再 rename，但这里简单直接写）
    with open(task_file, "w") as f:
        f.write(image_path)
    
    print(f"📨 任务已提交: {image_path}")
    print(f"📄 任务文件: {task_file}")

if __name__ == "__main__":
    main()