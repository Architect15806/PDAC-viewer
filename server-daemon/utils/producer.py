#!/usr/bin/env python3
import zmq
import logging

from .constants import MQ_CACHE_FILE, MQ_IPC_ADDR

def producer(task_info):
    """生产者：发送一个任务"""
    context = zmq.Context()
    socket = context.socket(zmq.PUSH)
    socket.connect(MQ_IPC_ADDR)
    logging.info("producer: 消息队列生产者启动成功")
    try:
        socket.send_string(task_info)
        logging.info(f"producer: 已发送至消息队列 {task_info}")
    except KeyboardInterrupt:
        pass
    finally:
        socket.close()
        context.term()