import hashlib
import json
import os
from pathlib import Path
import shutil


def extract_id(filename, prefix="", suffix="", to_int=True):
    """
    从文件名中根据前缀和后缀提取 ID
    
    Args:
        filename: 完整文件名
        prefix: 前缀字符串
        suffix: 后缀字符串
    
    Returns:
        提取的 ID 字符串，如果未找到则返回None
    """
    assert isinstance(filename, str), f"filename must be a string, not {type(filename)}"
    assert filename.startswith(prefix), f"filename must start with {prefix}, but got {filename}"
    assert filename.endswith(suffix), f"filename must end with {suffix}, but got {filename}"

    start_index = len(prefix)
    end_index = len(filename) - len(suffix)
    assert start_index < end_index, f"No ID found in filename {filename}"
    
    if to_int:
        return int(filename[start_index:end_index])
    else:
        return filename[start_index:end_index]


def copy_file(src_path, dst_path, overwrite=False):
    """
    将文件从源路径复制到目标路径
    
    Args:
        src_path (str): 源文件路径
        dst_path (str): 目标文件路径或目录路径
        overwrite (bool): 是否覆盖已存在的文件，默认为False
    
    Returns:
        bool: 复制成功返回True，失败返回False
    
    Raises:
        FileNotFoundError: 源文件不存在
        PermissionError: 权限不足
        shutil.SameFileError: 源文件和目标文件相同
    """
    # 检查源文件是否存在
    if not os.path.exists(src_path):
        raise FileNotFoundError(f"源文件不存在: {src_path}")
    
    # 检查源路径是否为文件
    if not os.path.isfile(src_path):
        raise ValueError(f"源路径不是文件: {src_path}")
    
    # 如果目标路径是目录，则在该目录下创建同名文件
    if os.path.isdir(dst_path):
        filename = os.path.basename(src_path)
        dst_path = os.path.join(dst_path, filename)
    
    # 检查目标文件是否已存在且不允许覆盖
    if os.path.exists(dst_path) and not overwrite:
        raise FileExistsError(f"目标文件已存在: {dst_path}")
    
    # 创建目标目录（如果不存在）
    dst_dir = os.path.dirname(dst_path)
    if dst_dir and not os.path.exists(dst_dir):
        os.makedirs(dst_dir, exist_ok=True)
    
    # 执行复制操作
    shutil.copy2(src_path, dst_path)
    return True


def save_json(json_data, json_path):
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(json_data, f, indent=4)

