#!/usr/bin/env python3
import zmq
import time
import threading
import os
import sys

from utils.constants import MQ_CACHE_FILE, MQ_IPC_ADDR

def clear_cache():
    if os.path.exists(MQ_CACHE_FILE):
        os.remove(MQ_CACHE_FILE)

def model_daemon():
    clear_cache()
    context = zmq.Context()
    socket = context.socket(zmq.PULL)
    socket.bind(MQ_IPC_ADDR)
    
    print("🔵 消费者启动，等待任务...")
    try:
        while True:
            msg = socket.recv_string()  # 阻塞接收消息
            print(f"📥 消费者收到: {msg}")
            time.sleep(1)  # 模拟处理耗时 1 秒
    except KeyboardInterrupt:
        pass
    finally:
        socket.close()
        context.term()

if __name__ == "__main__":
    model_daemon()
    