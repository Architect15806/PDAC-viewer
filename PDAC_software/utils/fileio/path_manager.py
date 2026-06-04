import hashlib
from pathlib import Path


def get_path_hash(path):
    abs_path = Path(path).resolve().as_posix()  # 统一用 / 分隔
    # 用 SHA1 哈希（足够短且碰撞概率极低）
    hash_obj = hashlib.sha1(abs_path.encode('utf-8'))
    return hash_obj.hexdigest()[:16]  # 取前16位（64TB空间也够用）