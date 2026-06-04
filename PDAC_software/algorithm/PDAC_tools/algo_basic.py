import numpy as np
from scipy import ndimage
from .nii_storage import NII_3D_Image as N3img
from scipy.ndimage import label, distance_transform_edt

import SimpleITK as sitk
from radiomics import featureextractor

class Constants:
    DEBUG = False
    INT_TYPE, FLOAT_TYPE = np.int32, np.float32
    PLACEHOLDER = np.inf

def format_check(matrix, binary=False, dim=0):
    if dim > 0:
        assert len(matrix.shape) == dim, f"Only {dim}D matrix is supported, but got matrix of shape {matrix.shape}"
    if binary:
        assert np.isin(matrix, [0, 1]).all(), f"Only 0 and 1 is allowed in this matrix, while got matrix of {np.unique(matrix)}"

def get_stats(data):
    """
    输入一个数值序列，返回其常用统计指标。
    
    参数:
        data: list, tuple, np.ndarray 等可迭代的数值序列
        
    返回:
        dict: 包含各项统计指标的字典
    """
    arr = np.asarray(data)
    
    if arr.size == 0:
        raise ValueError("输入序列不能为空")
    
    if not np.issubdtype(arr.dtype, np.number):
        raise ValueError("输入序列必须包含数值类型")
    
    stats = {
        'min': float(np.min(arr)),
        'max': float(np.max(arr)),
        'mean': float(np.mean(arr)),
        'median': float(np.median(arr)),
        'std': float(np.std(arr, ddof=0)),      # 总体标准差
        'std_sample': float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0,  # 样本标准差
        'range': float(np.max(arr) - np.min(arr)),  # 极差
        'q25': float(np.percentile(arr, 25)),   # 第一四分位数
        'q75': float(np.percentile(arr, 75)),   # 第三四分位数
        'iqr': float(np.percentile(arr, 75) - np.percentile(arr, 25)),  # 四分位距
        'count': int(arr.size),
        'sum': float(np.sum(arr))
    }
    
    return stats

def get_islands(matrix, neighbors=4):
    format_check(matrix, binary=True)
    assert neighbors in [4, 8], f"Only 4 or 8 neighbors are supported, but got {neighbors}"
    if neighbors == 4:
        island_matrix, island_num = label(matrix)
    elif neighbors == 8:
        structure = np.ones((3, 3), dtype=int)
        island_matrix, island_num = label(matrix, structure=structure)
    return island_matrix, island_num

def get_dist_trans(matrix, spacing=None):
    """每个 1 的位置被替换为其到最近 0 的欧氏距离"""
    format_check(matrix, binary=True)
    return distance_transform_edt(matrix, sampling=spacing)

def get_edge(matrix, width=1.5):
    """返回矩阵中图形的边缘"""

    format_check(matrix, binary=True, dim=2)
    assert width > 1, f"Edge width must be greater than 1, prefer 1.1, 1.5, but got {width}"
    return np.where(get_dist_trans(matrix) < width, 1, 0) * np.where(get_dist_trans(matrix) > 0, 1, 0)

def get_invert(matrix):
    """将 0 变 1，1 变 0"""
    format_check(matrix, binary=True)
    return 1 - matrix

def get_emit(matrix, fill_value=N3img.PLACEHOLDER):
    """将矩阵中的 0 替换为 1 到其的距离，将原本的 1 用 fill_value 占位"""
    format_check(matrix, binary=True, dim=2)
    return get_dist_trans(get_invert(matrix)) + np.where(matrix > 0, fill_value, 0)

def get_isotropic_sphere(radius_mm, spacing):
    """
    创建一个在物理空间中近似球形的结构元素。
    
    参数:
        radius_mm: 膨胀半径（毫米）
        spacing: [z_spacing, y_spacing, x_spacing]，单位 mm
    
    返回:
        结构元素（布尔数组）
    """
    # 计算每个方向需要多少个体素
    radii_voxels = [radius_mm / s for s in spacing]
    
    # 取最大半径对应的体素数，确保覆盖整个球
    max_radius_vox = int(np.ceil(max(radii_voxels)))
    
    # 创建立方体网格
    z, y, x = np.ogrid[-max_radius_vox : max_radius_vox + 1,
                        -max_radius_vox : max_radius_vox + 1,
                        -max_radius_vox : max_radius_vox + 1]
    
    # 计算物理空间中的欧氏距离（考虑 spacing）
    dist_sq = ((z * spacing[0]) ** 2 + (y * spacing[1]) ** 2 + (x * spacing[2]) ** 2)
    
    # 球形：距离 <= radius_mm^2
    sphere = dist_sq <= (radius_mm ** 2)
    
    return sphere.astype(N3img.INT_TYPE)

def get_difference(matrix_1, matrix_2, diff_value=-1):
    assert matrix_1.shape == matrix_2.shape, f"Matrix 1 ({matrix_1.shape}) and matrix 2 ({matrix_2.shape}) must have same shape"
    matrix_d = np.zeros_like(matrix_1, dtype=matrix_1.dtype)
    matrix_d[(matrix_1 == diff_value) | (matrix_2 == diff_value)] = diff_value
    
    # 条件掩码
    zmask_1, zmask_2 = (matrix_1 <= 0), (matrix_2 <= 0)
    
    # 情况1: matrix_1=0, matrix_2≠0 → 取 matrix_2
    mask1 = zmask_1 & (~zmask_2)
    matrix_d[mask1] = matrix_2[mask1]
    
    # 情况2: matrix_1≠0, matrix_2=0 → 取 matrix_1
    mask2 = (~zmask_1) & zmask_2
    matrix_d[mask2] = matrix_1[mask2]
    
    # 情况3: matrix_1≠0, matrix_2≠0 → 设为 diff_value (-1)
    mask3 = (~zmask_1) & (~zmask_2)
    matrix_d[mask3] = diff_value
    
    # 情况4: matrix_1=0, matrix_2=0 → 已经是 0，无需操作
    return matrix_d

import numpy as np
from scipy.ndimage import distance_transform_edt

def get_mask_dist(mask1, mask2, spacing=None):
    """
    计算两个二值掩码中前景对象之间的最短欧氏距离。
    
    Parameters:
        mask1, mask2: 2D (or 3D) numpy arrays of same shape, dtype=bool or int (0/1)
    
    Returns:
        float: 最短欧氏距离。若任一掩码无前景，返回 inf。
    """
    format_check(mask1, binary=True)
    format_check(mask2, binary=True)
    mask1 = np.asarray(mask1, dtype=bool)
    mask2 = np.asarray(mask2, dtype=bool)
    
    # 检查是否有前景
    if not np.any(mask1) or not np.any(mask2):
        return -1
    
    # 计算每个像素到 mask2 前景的欧氏距离
    dist_to_mask2 = get_dist_trans(~mask2, spacing=spacing)  # 注意：~mask2 将前景变 False（0）
    
    # 在 mask1 的前景位置中，找最小距离
    min_dist = np.min(dist_to_mask2[mask1])
    
    return float(min_dist)

def get_pos_mask_dist(pos_list, mask, spacing=None):
    """
    计算一组点到二值掩码中对象的物理欧氏距离（考虑各向异性间距）。
    
    Parameters:
        points: array-like of shape (N, 3) or list of [z, y, x]
                坐标必须是 **整数索引**（即在 mask 的 index space 中）
        mask: 3D numpy array of shape (D, H, W), dtype=bool or 0/1
        spacing: tuple (dz, dy, dx) — 物理间距
        
    Returns:
        distances: 1D numpy array of shape (N,), float
                   若点在 mask 内部，距离为 0；若 mask 为空，返回 inf
    """
    mask = np.asarray(mask, dtype=bool)

    # 如果 mask 无前景，所有距离为 -1
    if not np.any(mask):
        return np.full(len(pos_list), -1, dtype=float)
    
    # 生成物理距离图：每个像素到 mask 前景的物理距离
    dist_map = get_dist_trans(~mask, spacing=spacing)
    
    # 提取每个点对应的距离
    pos_z = np.asarray([pos[0] for pos in pos_list])
    pos_x = np.asarray([pos[1] for pos in pos_list])
    pos_y = np.asarray([pos[2] for pos in pos_list])
    
    dist_list = dist_map[pos_z, pos_x, pos_y]
    
    return dist_list

def get_radiomics_features(image, mask, spacing=None, bin_width=25.0):
    """
    使用 PyRadiomics 计算 3D ROI 的影像组学特征（支持物理 spacing）。
    
    参数:
        image (np.ndarray): 3D 图像, shape=(z, y, x)
        mask (np.ndarray): 3D 二值掩码, 同 shape, 0/1
        spacing (list or tuple): 物理间距 [sz, sy, sx] in mm (e.g., [1.0, 0.8, 0.8])
        bin_width (float): 灰度离散化步长（CT 推荐 25）
    
    返回:
        dict: Radiomics 特征
    """
    if image.shape != mask.shape:
        raise ValueError("Image and mask must have the same shape.")
    if mask.ndim != 3:
        raise ValueError("Only 3D inputs are supported.")
    if not (np.array_equal(np.unique(mask), [0, 1]) or np.array_equal(np.unique(mask), [0])):
        raise ValueError("Mask must be binary (0 and 1).")

    # 转为 SimpleITK Image
    image_sitk = sitk.GetImageFromArray(image.astype(np.float32))
    mask_sitk = sitk.GetImageFromArray(mask.astype(np.uint8))

    # 设置 spacing（如果提供）
    if spacing is not None:
        if len(spacing) != 3:
            raise ValueError("Spacing must be a 3-element list/tuple [z, y, x].")
        image_sitk.SetSpacing(spacing)
        mask_sitk.SetSpacing(spacing)

    # 配置提取器
    settings = {
        'binWidth': bin_width,
        'resampledPixelSpacing': None,  # 不重采样
        'interpolator': 'sitkBSpline'
    }
    extractor = featureextractor.RadiomicsFeatureExtractor(**settings)
    
    # 启用所有特征类
    for feature_class in ['firstorder', 'glcm', 'gldm', 'glrlm', 'glszm', 'ngtdm']:
        extractor.enableFeatureClassByName(feature_class)

    # 提取特征
    feature_vector = extractor.execute(image_sitk, mask_sitk)
    features = {k: v for k, v in feature_vector.items() if not k.startswith('diagnostics_')}
    
    return features



def morgh_dilation(matrix, iterations=1, structure=None):
    # format_check(matrix)
    if np.isin(matrix, [0, 1]).all():
        return ndimage.binary_dilation(matrix, iterations=iterations, structure=structure)
    else:
        return ndimage.grey_dilation(matrix, size=iterations, structure=structure)

def morgh_rad_dilation(rad_mat):
    """根据 rad_mat 中非零处保存的浮点数值来进行对应尺度的膨胀"""
    if not np.any(rad_mat > 0):
        return np.zeros_like(rad_mat, dtype=bool)

    d, h, w = rad_mat.shape  # 获取深度、高度和宽度
    # 创建坐标网格
    z, y, x = np.ogrid[:d, :h, :w]

    mask = np.zeros((d, h, w), dtype=bool)

    # 遍历所有非零半径的位置
    nonzero_pos = np.argwhere(rad_mat > 0)
    for i, j, k in nonzero_pos:
        r = rad_mat[i, j, k]
        if r <= 0:
            continue
        # 计算每个点到 (i, j, k) 的欧氏距离平方（避免开方）
        dist_sq = (x - k) ** 2 + (y - j) ** 2 + (z - i) ** 2
        # 判断是否在球体内（<= r^2）
        mask |= (dist_sq <= r**2)

    return mask

def morgh_fill_ambiguous(matrix):
    """
    将 matrix 中值为 -1 的像素，根据到各前景类别的最近距离，分配给最近的类别（忽略背景 0）。
    Parameters:
        matrix: 2D/3D numpy array, dtype=int
               >0: foreground class id
                0: background (ignored)
               -1: ambiguous / to be filled
    Returns:
        filled_label: same shape as label, with -1 replaced by nearest class id
    """
    matrix = np.asarray(matrix)
    output = matrix.copy()
    
    # 获取所有唯一前景类别（>0）
    classes = np.unique(matrix[matrix > 0])
    if len(classes) == 0:
        # 没有前景，直接返回（或可选：将 -1 设为 0）
        output[output == -1] = 0
        return output

    # 初始化距离和类别索引
    min_distance = np.full_like(matrix, np.inf, dtype=float)
    nearest_class = np.zeros_like(matrix, dtype=matrix.dtype)

    # 对每个类别，计算其到所有位置的距离，并更新最近类别
    for cls in classes:
        # 创建该类别的二值掩码
        mask = (matrix == cls)
        # 计算每个像素到该类别最近点的欧氏距离
        dist = distance_transform_edt(~mask)  # 注意：distance_transform_edt 计算到 True 的距离，所以用 ~mask
        
        # 找出比当前记录更近的位置
        closer = dist < min_distance
        min_distance[closer] = dist[closer]
        nearest_class[closer] = cls

    # 将原 label 中为 -1 的位置替换为 nearest_class 对应值
    ambiguous_mask = (matrix == -1)
    output[ambiguous_mask] = nearest_class[ambiguous_mask]
    
    return output