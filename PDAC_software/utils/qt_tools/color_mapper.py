import json
import os
import math
from typing import List, Dict, Tuple

from ..constants import COLOR_MAPPER_JSON_PATH

class AdaptiveColorMapper:
    """
    自适应颜色映射器：
    - 从 JSON 文件加载预定义颜色
    - 对未定义的 label_id，生成与现有颜色最不同的新颜色
    - 自动将新颜色保存回 JSON
    """

    def __init__(self, avoid_black: bool = True):
        """
        :param json_path: 颜色配置 JSON 文件路径
        :param avoid_black: 是否避免生成黑色（默认 True）
        """
        self.avoid_black = avoid_black
        self._color_dict = self._load_colors()
        self._rgb_list = list(self._color_dict.values())  # 用于计算差异

    def _load_colors(self) -> Dict[int, List[int]]:
        """从 JSON 加载颜色映射"""
        if os.path.exists(COLOR_MAPPER_JSON_PATH):
            with open(COLOR_MAPPER_JSON_PATH, 'r', encoding='utf-8') as f:
                # JSON 键是字符串，需转为 int
                data = json.load(f)
                return {int(k): v for k, v in data.items()}
        else:
            # 文件不存在，创建空字典
            return {}

    def _save_colors(self):
        """将当前颜色字典保存回 JSON"""
        # 确保目录存在
        os.makedirs(os.path.dirname(COLOR_MAPPER_JSON_PATH), exist_ok=True)
        with open(COLOR_MAPPER_JSON_PATH, 'w', encoding='utf-8') as f:
            json.dump(
                {str(k): v for k, v in self._color_dict.items()},
                f,
                indent=2,
                ensure_ascii=False
            )

    def _rgb_to_lab(self, rgb: List[int]) -> Tuple[float, float, float]:
        """
        将 RGB 转换为 CIELAB（更符合人眼感知的颜色空间）
        简化版：先转 XYZ，再转 LAB
        """
        r, g, b = [x / 255.0 for x in rgb]

        # Gamma correction
        def _gamma(c):
            return c ** (1/2.4) * 1.055 - 0.055 if c > 0.0031308 else 12.92 * c

        if r > 0.04045:
            r = ((r + 0.055) / 1.055) ** 2.4
        else:
            r = r / 12.92
        if g > 0.04045:
            g = ((g + 0.055) / 1.055) ** 2.4
        else:
            g = g / 12.92
        if b > 0.04045:
            b = ((b + 0.055) / 1.055) ** 2.4
        else:
            b = b / 12.92

        # RGB to XYZ (D65 illuminant)
        x = r * 0.4124 + g * 0.3576 + b * 0.1805
        y = r * 0.2126 + g * 0.7152 + b * 0.0722
        z = r * 0.0193 + g * 0.1192 + b * 0.9505

        # Normalize by D65 white point
        x /= 0.95047
        y /= 1.00000
        z /= 1.08883

        def _f(t):
            return t ** (1/3) if t > 0.008856 else (7.787 * t + 16 / 116)

        fx, fy, fz = _f(x), _f(y), _f(z)
        L = 116 * fy - 16
        a = 500 * (fx - fy)
        b_val = 200 * (fy - fz)
        return L, a, b_val

    def _delta_e_cie76(self, lab1: Tuple, lab2: Tuple) -> float:
        """计算两个 LAB 颜色的欧氏距离（CIE76）"""
        return math.sqrt(
            (lab1[0] - lab2[0]) ** 2 +
            (lab1[1] - lab2[1]) ** 2 +
            (lab1[2] - lab2[2]) ** 2
        )

    def _find_most_different_color(self) -> List[int]:
        """
        在 RGB 空间中采样候选颜色，选择与现有颜色平均差异最大的那个
        """
        best_color = [255, 255, 255]  # 初始为白色
        best_score = -1

        # 采样策略：在 HSV 空间螺旋采样 N 个点
        num_samples = 2000
        golden_angle = math.pi * (3 - math.sqrt(5))  # 黄金角弧度

        existing_labs = [self._rgb_to_lab(rgb) for rgb in self._rgb_list]

        for i in range(num_samples):
            # 生成 HSV 候选
            hue = i * golden_angle % (2 * math.pi)
            saturation = 0.8 + 0.2 * (i % 10) / 10  # 高饱和
            value = 0.8 + 0.2 * (i % 7) / 7          # 高亮度

            # HSV to RGB
            h = hue
            c = value * saturation
            x = c * (1 - abs((h / math.pi * 3) % 2 - 1))
            m = value - c

            if 0 <= h < math.pi / 3:
                r, g, b = c, x, 0
            elif h < 2 * math.pi / 3:
                r, g, b = x, c, 0
            elif h < math.pi:
                r, g, b = 0, c, x
            elif h < 4 * math.pi / 3:
                r, g, b = 0, x, c
            elif h < 5 * math.pi / 3:
                r, g, b = x, 0, c
            else:
                r, g, b = c, 0, x

            rgb = [
                int((r + m) * 255),
                int((g + m) * 255),
                int((b + m) * 255)
            ]

            # 跳过黑色（如果需要）
            if self.avoid_black and sum(rgb) < 30:
                continue

            # 计算与所有现有颜色的最小差异（保守策略）
            lab = self._rgb_to_lab(rgb)
            min_diff = min(
                self._delta_e_cie76(lab, ex_lab) for ex_lab in existing_labs
            ) if existing_labs else 100

            if min_diff > best_score:
                best_score = min_diff
                best_color = rgb

        return best_color

    def __getitem__(self, label_id: int) -> List[int]:
        """支持 color_mapper[label_id] 语法"""
        if not isinstance(label_id, int):
            raise KeyError("Label ID must be an integer")

        if label_id in self._color_dict:
            return self._color_dict[label_id]

        # 生成新颜色
        new_color = self._find_most_different_color()
        self._color_dict[label_id] = new_color
        self._rgb_list.append(new_color)

        # 保存回 JSON
        self._save_colors()

        return new_color