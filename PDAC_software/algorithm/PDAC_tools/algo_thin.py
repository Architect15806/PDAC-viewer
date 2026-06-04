import json
import os
import ast
import kimimaro
import numpy as np
from scipy import ndimage
from tqdm import tqdm
from scipy.spatial.distance import pdist, squareform

from .log_manager import Logger
from .nii_storage import NII_3D_Image as N3img
from .skeleton_graph import Skeleton, Vertex, Edge
from .algo_basic import (
    Constants,
    get_islands,
    get_radiomics_features, 
    get_stats, get_difference, get_dist_trans, get_mask_dist, get_pos_mask_dist, 
    morgh_fill_ambiguous, morgh_dilation, morgh_rad_dilation
)

class Calc_Thin(Constants):

    def __init__(self, label_n3i: N3img, vss_id: int, tum_id: int, print_log=False):
        self.log = Logger(enable=print_log)

        self.label_n3i = label_n3i
        self.label_vss = np.where(self.label_n3i.get_image() == vss_id, 1, 0).astype(self.INT_TYPE)
        self.label_tum = np.where(self.label_n3i.get_image() == tum_id, 1, 0).astype(self.INT_TYPE)
        self.shape = self.label_n3i.shape
        self.spacing = self.label_n3i.spacing
        self._init_kimi_skel(label=self.label_vss)  # 获取骨架 self.skels

        for skel in self.skels:
            skel.optim_remove_short_end_edg(min_len=20)
        self._on_skel_update()

    @classmethod
    def init_by_path(cls, label_path, vss_id=N3img.ART, print_log=False):
        label_n3i = N3img.read_nii(label_path)
        return Calc_Thin(label_n3i, vss_id, N3img.TUM, print_log=print_log)

    def save_cache(self, cache_dir):
        data_mat = {
            "label_arr": self.label_n3i.get_image(),
            "label_vss": self.label_vss,
            "label_tum": self.label_tum,
            "skel_mask": self.skel_mask,
            "skel_eoid_mat": self.skel_eoid_mat,
            "skel_rad_mat": self.skel_rad_mat,
            "skel_ads_mat": self.skel_ads_mat,
            "vss_tum_dist": self.vss_tum_dist,
            "tum_dist_mat": self.tum_dist_mat,
            "tum_id_mat": self.tum_id_mat,
            "tum_feat": self.tum_feat,
        }
        data_mat = {k: np.asarray(v) for k, v in data_mat.items() if v is not None}
        
        data_basic = {
            "shape": self.shape,
            "spacing": self.label_n3i.spacing,
            "direction": self.label_n3i.direction,
            "origin": self.label_n3i.origin,
            "eoid_eid_map": {int(k): (int(v[0]), int(v[1])) for k, v in self.eoid_eid_map.items()},
            "eid_eoid_map": {str(k): int(v) for k, v in self.eid_eoid_map.items()},
        }

        os.makedirs(cache_dir, exist_ok=True)
        np.savez_compressed(os.path.join(cache_dir, "data_mat.npz"), **data_mat)
        json.dump(data_basic, open(os.path.join(cache_dir, "data_basic.npz"), 'w'), indent=4)

        for i, skel in enumerate(self.skels):
            Skeleton.save_json(skel, os.path.join(cache_dir, f"skel_{i}.json"))

    @classmethod
    def init_by_cache(cls, cache_dir, print_log=False):
        calc_thin = cls.__new__(cls)
        calc_thin.log = Logger(enable=print_log)

        data_mat = np.load(os.path.join(cache_dir, "data_mat.npz"), allow_pickle=True)
        data_basic = json.load(open(os.path.join(cache_dir, "data_basic.npz"), 'r'))

        calc_thin.shape = data_basic["shape"]
        calc_thin.spacing = data_basic["spacing"]

        calc_thin.label_n3i = N3img.__new__(N3img)
        calc_thin.label_n3i.direction = data_basic["direction"]
        calc_thin.label_n3i.spacing = data_basic["spacing"]
        calc_thin.label_n3i.origin = data_basic["origin"]
        calc_thin.label_n3i.image = data_mat["label_arr"]
        calc_thin.label_n3i.shape = data_basic["shape"]

        calc_thin.label_vss = data_mat["label_vss"]
        calc_thin.label_tum = data_mat["label_tum"]
        calc_thin.skel_mask = data_mat["skel_mask"]
        calc_thin.skel_eoid_mat = data_mat["skel_eoid_mat"]
        calc_thin.skel_rad_mat = data_mat["skel_rad_mat"]
        calc_thin.skel_ads_mat = data_mat["skel_ads_mat"]
        calc_thin.vss_tum_dist = data_mat["vss_tum_dist"]
        calc_thin.tum_dist_mat = data_mat["tum_dist_mat"]
        calc_thin.tum_id_mat = data_mat["tum_id_mat"]
        calc_thin.tum_feat = data_mat["tum_feat"]

        
        

        calc_thin.skels, skeid = [], 0
        while os.path.exists(os.path.join(cache_dir, f"skel_{skeid}.json")):
            skel = Skeleton.load_json(os.path.join(cache_dir, f"skel_{skeid}.json"), log=calc_thin.log)
            calc_thin.skels.append(skel)
            skeid += 1

        
        calc_thin.eoid_eid_map = {int(k): v for k, v in data_basic["eoid_eid_map"].items()}
        calc_thin.eid_eoid_map = {ast.literal_eval(k): v for k, v in data_basic["eid_eoid_map"].items()}

        return calc_thin

        
        


    def _get_kimi_params(self, label):
        return {
            "all_labels": label,
            "teasar_params": {
                # scale: 多倍球半径。决定了“清理半径”。值越大，骨架越简洁（分叉越少）；值越小，对细微分支越灵敏。血管建议 1.2 - 2.0。
                "scale": 1.5, 

                # const: 最小球半径。单位是物理单位（由 anisotropy 决定）。防止在极细血管处球体消失。建议设为最小血管半径的一半。
                # "const": 300,
                'const': 1,

                # pdrf_scale: 权重系数。越大越强制路径走在 DBF（离边界最远的地方）最大的位置。
                "pdrf_scale": 100000,

                # pdrf_exponent: 距离场权重指数。控制路径对“中心”的趋向性。值越高，路径越倾向于走血管正中心。建议保持 4 或 6。
                "pdrf_exponent": 4,

                # soma_...: 胞体相关参数。血管没有胞体，这些参数通常用于处理血管中极其粗大的结节。如果血管粗细均匀，可忽略；如果有巨大的动脉瘤结构，可参考默认值。
                "soma_acceptance_threshold": 3500,
                "soma_detection_threshold": 750,
                "soma_invalidation_const": 300,
                "soma_invalidation_scale": 2,
                
                # "soma_acceptance_threshold": 3500,  # physical units
                # "soma_detection_threshold": 1100,  # physical units
                # "soma_invalidation_const": 300,  # physical units
                # "soma_invalidation_scale": 1.0,
            },
            # anisotropy: 物理分辨率（各向异性系数）。表示 z, x, y 三个轴向每个像素对应的物理距离（如纳米或微米）
            # "anisotropy": self.label_n3i.spacing,
            "anisotropy": (1, 1, 1),  # 实践表明这里不要设置 spacing，否则会让一些骨架提取很奇怪

            # object_ids: 如果你只想处理特定的血管段（例如 ID 为 5 的血管），传入 [5]。默认 None 会处理图中所有非零标签
            "object_ids": None, 

            # dust_threshold: 碎屑阈值。体积小于此值（像素数）的连通域将被忽略。
            "dust_threshold": 1000,

            # progress: 是否显示进度条。
            "progress": False, 

            # fix_branching: 修正分支点位置。务必设为 True。它能让血管的分叉点处于更符合解剖学逻辑的位置（即分叉处），虽然会增加计算耗时。
            "fix_branching": True, 

            # in_place: 在预处理阶段是否允许直接修改你传入的原始 all_labels 数组，还是先创建一个该数组的副本再进行操作。
            "in_place": False, 

            # fix_borders: 确保切片边缘的骨架端点对齐。如果你是分块处理大图并需要后期拼接，设为 True。
            "fix_borders": True, 

            # parallel: 性能关键。设为 0 或 -1 会使用所有 CPU 核心。血管数据大时，建议开启并行。彩蛋：源码中显示，设为 -1 或 -2 会在控制台打印《火影忍者》君麻吕（Kimimaro）的台词。
            "parallel": 1, 

            # parallel_chunk_size: 默认 100 决定了每一批次提交给子进程处理的任务数量（即血管实例的数量）
            "parallel_chunk_size": 100,

            # 如果你知道某些血管必须经过的具体坐标（如已知的突触或出入口），可以将坐标放入列表。
            "extra_targets_before": [], 
            "extra_targets_after": [],

            # fill_holes: 是否预先填充空洞。强烈建议血管处理时开启 (True)。血管腔内部如果因为分割质量问题出现“空心”或“小洞”，会导致提取出错误的环形骨架。
            "fill_holes": False, 

            # fix_avocados: “牛油果”保护机制。针对细胞核（核）和胞体（肉）被分割成两个嵌套标签的情况。血管处理通常设为 False。这是专门为神经元胞体设计的。
            "fix_avocados": False,

            # voxel_graph: 除非你有特殊的连通性图（例如处理自接触的血管），否则保持默认
            "voxel_graph": None
        }
        
    def _init_kimi_skel(self, label):
        kimi_params = self._get_kimi_params(label=label)
        kimi_skels = kimimaro.skeletonize(**kimi_params)

        # 可能存在多个 skeleton
        self.skels = []
        for isl_id in kimi_skels.keys():
            kimi_skel = kimi_skels[isl_id]
            
            vertices = kimi_skel.vertices
            radius = kimi_skel.radius
            edges = kimi_skel.edges  # 获取边信息
            skel = Skeleton(vertices=vertices, radius=radius, edges=edges, shape=self.shape, log=self.log)
            self.skels.append(skel)
        
        self._on_skel_update()

    def _on_skel_update(self):
        # 最好在这里初始化好需要用的这些玩意，getin = get and init

        self.skel_mask = None
        self.getin_skel_mask()

        self.skel_eoid_mat, self.eoid_eid_map, self.eid_eoid_map = None, {}, {}
        self.getin_skel_eoid_mat()

        self.skel_rad_mat = None
        self.getin_skel_rad_mat()
    
        self.skel_ads_mat = None
        self.getin_skel_ads_mat(bar=False)

        self.vss_tum_dist = None
        self.getin_vss_tum_dist()

        self.tum_dist_mat = None
        self.getin_tum_dist_mat()

        self.tum_id_mat, self.tum_feat = None, None
        self.getin_tum_feat()

        self.branch_inited = False

    def is_pos_within(self, pos):
        if 0 <= pos[0] < self.shape[0] and 0 <= pos[1] < self.shape[1] and 0 <= pos[2] < self.shape[2]:
            return True
        else:
            return False
    
    def get_blank_mask(self, dtype):
        return np.zeros(self.label_n3i.shape, dtype=dtype)

    def get_label_vss(self):
        return self.label_vss.copy()
    
    def get_label_tum(self):
        return self.label_tum.copy()

    def getin_skel_mask(self):
        """
        将骨架点绘制到新的 numpy 矩阵中，标记为 1，其他地方为 0（使用了缓存机制）
        返回: 与原图像相同形状的二值矩阵
        """
        if self.skel_mask is not None:
            return self.skel_mask.copy()
        skel_mask = self.get_blank_mask(dtype=self.INT_TYPE)
        for skel in self.skels:
            skel_mask += skel.get_skel_mask().astype(self.INT_TYPE)
        self.skel_mask = skel_mask
        return skel_mask.copy()
    
    def getin_skel_eoid_mat(self):
        """
        将骨架点绘制到新的 numpy 矩阵中，标记为该处的 eoid，其他地方为 0（使用了缓存机制）
        eoid 是每个骨架的 eid 在整张图像中的外化版本，如果存在多条骨架，则存在一个映射关系
        eoid 的范围也是从 0 开始的
        返回: 与原图像相同形状的二值矩阵
        """
        if self.skel_eoid_mat is not None:
            return self.skel_eoid_mat.copy()
        skel_eoid_mat = self.get_blank_mask(dtype=self.INT_TYPE)
        base_eoid, eoid_eid_map, eid_eoid_map = 0, {}, {}
        for skel in self.skels:
            mat = skel.get_skel_mask_with_eid().astype(self.INT_TYPE)  # 这里 mat 中的值实际上是 eidp = eid + 1

            for eidp in list(np.unique(mat)):
                if eidp > 0:
                    eid = eidp - 1
                    eoid = base_eoid + eid   # 全局唯一的 eoid，范围是从 0 开始的
                    eoid_eid_map[eoid] = (self.skels.index(skel), eid)  # 正向查询： eoid -> (skeid, eid)
                    eid_eoid_map[(self.skels.index(skel), eid)] = eoid  # 反向查询： (skeid, eid) -> eoid

            mat = np.where(mat > 0, mat + base_eoid, 0)  # 原来 mat 的最小值是 1，所以直接加不用担心
            
            skel_eoid_mat += mat
            base_eoid = np.max(skel_eoid_mat) + 1

            # 例如，第一个骨架的 eid 是 (0, 1, 2)，第二个骨架的 eid 是 (0, 1)
            # 那么第一个骨架的 eoid 就是 (0, 1, 2)，此时 base_eoid 变为 (2 + 1 = 3)
            # 第二个骨架的 eoid 则为 (3 + 0 = 3, 3 + 1 = 4)，如此保证了 eoid 的全局唯一性
        self.skel_eoid_mat = skel_eoid_mat

        self.eoid_eid_map, self.eid_eoid_map = eoid_eid_map, eid_eoid_map

        # 注意：self.skel_eoid_mat 中的 eoid 也是从 1 开始的，也就是真实的 eoid 需要减 1
        return self.skel_eoid_mat.copy()

    def getin_skel_rad_mat(self):
        """
        将骨架点绘制到新的 numpy 矩阵中，标记为该处的 radius，其他地方为 0（使用了缓存机制）
        返回: 与原图像相同形状的二值矩阵
        """
        if self.skel_rad_mat is not None:
            return self.skel_rad_mat
        
        skel_rad_mat = self.get_blank_mask(dtype=self.FLOAT_TYPE)
        
        for skel in self.skels:
            for vtx in skel.vtx.values():
                skel_rad_mat[vtx.pos] = vtx.radius
        self.skel_rad_mat = skel_rad_mat
        return skel_rad_mat
    
    def getin_skel_ads_mat(self, bar=False):
        """adsorption"""
        if self.skel_ads_mat is not None:
            return self.skel_ads_mat.copy()
        
        label_vss = self.get_label_vss()
        skel_rad_mat = self.getin_skel_rad_mat()
        skel_eoid_mat = self.getin_skel_eoid_mat()
        rad_uni_list, eoid_uni_list = np.unique(skel_rad_mat), np.unique(skel_eoid_mat)
        skel_ads_draft = self.get_blank_mask(dtype=self.INT_TYPE)
        # skel_ads_draft = np.where(self.get_label_vss() > 0, -1, 0)  # 直接让所有血管区域处于争议区 (-1)

        pbar = tqdm(eoid_uni_list, desc="Generating Adsorption Draft") if bar else eoid_uni_list
        for eoid in pbar:
            edg_mask = np.where(skel_eoid_mat == eoid, 1, 0)
            edg_rad_mask = edg_mask * skel_rad_mat
            # 一条边上的所有骨架点按半径膨胀，组成一个新的 mask
            skel_rad_dil_mask = morgh_rad_dilation(edg_rad_mask) * eoid
            # 新的血管段 mask 与 draft 求并集，并将交集部分列为争议区
            skel_ads_draft = get_difference(skel_ads_draft, skel_rad_dil_mask, diff_value=-1)
        # 现在各个边都对应了自己的血管段 mask，争议区用 -1 表示

        # 将应该在血管内但尚未涉及的部分也列为争议区
        skel_ads_draft[(label_vss > 0) & (skel_ads_draft <= 0)] = -1
        skel_ads_draft *= label_vss  # 防止任何越界行为

        self.skel_ads_mat = morgh_fill_ambiguous(skel_ads_draft)
        return self.skel_ads_mat.copy()
        
    def getin_vss_tum_dist(self):
        if self.vss_tum_dist is not None:
            return self.vss_tum_dist
        self.vss_tum_dist = get_mask_dist(self.get_label_tum(), self.get_label_vss(), spacing=self.spacing)
        return self.vss_tum_dist

    def getin_tum_dist_mat(self):
        if self.tum_dist_mat is not None:
            return self.tum_dist_mat.copy()
        self.tum_dist_mat = get_dist_trans(np.where(self.get_label_tum() > 0, 0, 1), spacing=self.spacing)
        return self.tum_dist_mat.copy()
    
    def get_edg_by_eoid(self, eoid):
        skeid, eid = self.eoid_eid_map[eoid]
        skel = self.skels[skeid]
        eid = int(eid)
        return {"eoid": int(eoid), "eid": eid, "skel": skel, "edg": skel.get_edge(eid)}

    def get_edg_by_pos(self, pos):
        skel_ads_mat = self.getin_skel_ads_mat()
        eoid = int(skel_ads_mat[pos[0], pos[1], pos[2]]) - 1
        if eoid < 0:
            return None
        edg_dict = self.get_edg_by_eoid(eoid)
        return edg_dict
        # skel, eid = self.eoid_map[eoid]
        # eid = int(eid)
        # return {"eoid": int(eoid), "eid": eid, "skel": skel, "edg": skel.get_edge(eid)}
    
    def get_thin_feat_by_pos(self, pos):
        edg_info = self.get_edg_by_pos(pos)
        if edg_info is None:
            return None
        eoid, eid, skel, edg = edg_info["eoid"], edg_info["eid"], edg_info["skel"], edg_info["edg"]

        # 获取边的吸附掩码
        skel_ads_mat = self.getin_skel_ads_mat()
        edg_ads_mask = np.where(skel_ads_mat == eoid + 1, 1, 0).astype(self.INT_TYPE)

        # 与肿瘤的距离
        label_vss, label_tum = self.get_label_vss(), self.get_label_tum()
        edg_tum_dist = get_mask_dist(label_tum, edg_ads_mask, spacing=self.spacing)
        vss_tum_dist = self.getin_vss_tum_dist()

        # 逐个骨架点计算
        tum_dist_mat = self.getin_tum_dist_mat()
        
        vtx_tum_dist_list = []
        vtx_tum_dist_list = [float(tum_dist_mat[v.pos]) for v in edg.vtx]
        # vtx_tum_dist_stats = get_stats(vtx_tum_dist_list)

        vtx_rad_list = [float(v.radius) for v in edg.vtx]  # R list
        vtx_rad_stats = get_stats(vtx_rad_list)  # R feat

        rad_mul_dist_list = [r * d for r, d in zip(vtx_rad_list, vtx_tum_dist_list)]  # D list
        rad_mul_dist_stats = get_stats(rad_mul_dist_list)  # D feat

        thin_feat = {
            "edg_len": len(edg),
            "edg_tum_dist": float(edg_tum_dist),
            "vss_tum_dist": float(vss_tum_dist),

            "Rmin": vtx_rad_stats["min"],
            "Rmax": vtx_rad_stats["max"],
            "Rmean": vtx_rad_stats["mean"],
            "Rmid": vtx_rad_stats["median"],
            "Rstd": vtx_rad_stats["std"],
            "Rrange": vtx_rad_stats["range"],

            "Dmin": rad_mul_dist_stats["min"],
            "Dmax": rad_mul_dist_stats["max"],
            "Dmean": rad_mul_dist_stats["mean"],
            "Dmid": rad_mul_dist_stats["median"],
            "Dstd": rad_mul_dist_stats["std"],
            "Drange": rad_mul_dist_stats["range"],
        }
        return thin_feat
    
    def init_branch(self, branch_num):
        """每一个 branch_id 对应一个分支，存储为 self.branch_map 中的 eoid 的集合"""
        self.branch_num = branch_num
        # self.branch_map = {i: set() for i in range(1, branch_num + 1)}
        self.branch_map = {}
        self.eoid_branched_set = set()
        self.branch_inited = True

    def set_branch_by_pos(self, pos, branch_id):
        assert self.branch_inited, "Branch not inited, call init_branch() first"
        edg_dict = self.get_edg_by_pos(pos)
        if edg_dict is None:
            return
        eoid, eid, skel, edg = edg_dict["eoid"], edg_dict["eid"], edg_dict["skel"], edg_dict["edg"]
        self.branch_map.setdefault(branch_id, set()).add(eoid)
        self.eoid_branched_set.add(eoid)

    def branch_flood_fill(self):
        # 沿着每一个已标注的 branch 进行泛洪算法
        assert self.branch_inited, "Branch not inited, call init_branch() first"
        for branch_id in self.branch_map.keys():
            eoid_set = self.branch_map[branch_id]
            add_count = 1  # 这里只是让循环开始
            while add_count > 0:
                add_count = 0  # 检测是否这轮循环增加了新的 eoid，每次循环开始时重置为 0
                eoid_set_cpy = eoid_set.copy()  # eoid_set 在扩展过程中会变化，所以需要一个副本

                # 对每一个当前 branch 内的 eoid 进行扩展算法
                for eoid in eoid_set:
                    edg_dict = self.get_edg_by_eoid(eoid)
                    skel, edg = edg_dict["skel"], edg_dict["edg"]

                    # 检查每一个 edg 的连接边 conn_edg
                    for conn_edg in edg.connections:
                        conn_eoid = self.eid_eoid_map[(self.skels.index(skel), conn_edg.idx)]

                        # 如果该连接边还没有被分配 branch，则将其加入当前 branch
                        if conn_eoid not in self.eoid_branched_set:
                            self.eoid_branched_set.add(conn_eoid)  # 标记为已分配 branch
                            eoid_set_cpy.add(conn_eoid)  # 加入当前 branch 继续扩展
                            add_count += 1  # 本轮循环增加了新的 eoid
                eoid_set = eoid_set_cpy  # 更新 eoid_set 以便下一轮循环使用

            self.branch_map[branch_id] = eoid_set_cpy  # 更新 branch 的 eoid 集合

        union_size = len(set().union(*self.branch_map.values()))
        total_size = sum(len(s) for s in self.branch_map.values())
        assert union_size == total_size, "Branch flood fill error: overlapping eoid in branches"

    def get_branch_mat(self):
        assert self.branch_inited, "Branch not inited, call init_branch() first"
        
        skel_ads_mat = self.getin_skel_ads_mat().astype(self.INT_TYPE)

        # 将初始值的基线抬高，防止与 branch_id 冲突
        # 若 self.branch_num = 5，则所有的其他血管段落的起始值为 6
        branch_mat = skel_ads_mat.copy()
        branch_mat[branch_mat > 0] += self.branch_num
        for branch_id in self.branch_map.keys():
            for eoid in self.branch_map[branch_id]:
                branch_mat[skel_ads_mat == eoid + 1] = branch_id
        
        return branch_mat

    def getin_tum_feat(self):

        if self.tum_id_mat is not None and self.tum_feat is not None:
            return self.tum_id_mat, self.tum_feat
        
        label_vss = self.get_label_vss()
        label_tum = self.get_label_tum()
        spacing = np.array(self.spacing, dtype=float)

        self.tum_id_mat, tum_num = get_islands(label_tum, neighbors=4)

        tum_feat = {}

        for tum_id in range(1, int(tum_num) + 1):
            mask = np.where(self.tum_id_mat == tum_id, 1, 0).astype(bool)
            
            # 1. 体积 (Volume)
            volume_voxels = np.sum(mask)
            volume_mm3 = volume_voxels * np.prod(spacing)
            T_volume = volume_mm3

            # 2. 表面积 (Surface Area)
            # 使用 6 连通性计算表面体素（邻接面共享）
            surface_mask = ndimage.binary_dilation(mask, structure=np.ones((3,3,3))) ^ mask
            surface_area_mm2 = np.sum(surface_mask) * np.sum(spacing[0] * spacing[1])  # 每个面面积为 dx*dy, dy*dz, dz*dx
            # 更精确：每个方向贡献不同，我们按每个面的面积加权
            surface_area_mm2 = 0
            for i in range(3):
                face_area = np.prod(spacing[np.roll(range(3), -i)])
                surface_area_mm2 += np.sum(surface_mask) * face_area / 6  # 假设均匀分布
            # 更简单但准确的方法：用 marching cubes 或 6-connected 面数
            # 这里使用更稳健的 6-connected 方法
            surface_area_mm2 = 0
            for i in range(3):
                shift = [0]*3
                shift[i] = 1
                neighbor = np.roll(mask, shift, axis=i)
                diff = mask ^ neighbor
                area = np.sum(diff) * np.prod(spacing[np.setdiff1d(range(3), [i])])
                surface_area_mm2 += area / 2  # 每个面被两个体素共享
            T_surface = surface_area_mm2

            # 3. 球形度 (Sphericity)
            if T_surface == 0:
                T_sphere = 0
            else:
                T_sphere = (np.pi**(1/3) * 6 * T_volume**(2/3)) / T_surface

            # 4. 紧凑性 (Compactness)
            if T_volume == 0:
                T_compact = 0
            else:
                T_compact = T_surface / T_volume

            # 5. 最大直径 (Maximum 3D Diameter)
            coords = np.argwhere(mask)
            if len(coords) < 2:
                T_maxD = 0
            else:
                coords = coords.astype(float)
                # 应用 spacing 转换到物理坐标
                coords[:, 0] *= spacing[0]
                coords[:, 1] *= spacing[1]
                coords[:, 2] *= spacing[2]
                distances = pdist(coords, metric='euclidean')
                T_maxD = np.max(distances)

            # 6. 主轴、次轴、中轴长度（通过 PCA）
            if len(coords) < 3:
                T_majorAxis = T_mediumAxis = T_minorAxis = 0
                T_flat, centroid, eigenvecs, eigenvals = 0, 0, 0, 0

            else:
                # 计算质心
                centroid = np.mean(coords, axis=0)
                # 移动到原点
                centered_coords = coords - centroid
                # 协方差矩阵
                cov_matrix = np.cov(centered_coords.T)
                # 特征值分解
                eigenvals, eigenvecs = np.linalg.eigh(cov_matrix)
                # 按特征值从大到小排序
                idx = np.argsort(eigenvals)[::-1]
                eigenvals = eigenvals[idx]
                eigenvecs = eigenvecs[:, idx]

                # 主轴、中轴、次轴长度
                T_majorAxis = np.sqrt(eigenvals[0])
                T_mediumAxis = np.sqrt(eigenvals[1])
                T_minorAxis = np.sqrt(eigenvals[2])

                # 扁平度
                if T_mediumAxis == 0:
                    T_flat = 0
                else:
                    T_flat = T_majorAxis / T_mediumAxis

            # 返回结果
            tum_feat[tum_id] = {
                "T_surface": T_surface,
                "T_volume": T_volume,
                "T_sphere": T_sphere,
                "T_compact": T_compact,
                "T_maxD": T_maxD,
                "T_majorAxis": T_majorAxis,
                "T_minorAxis": T_minorAxis,
                "T_flat": T_flat,
                "centroid": centroid,
                "eigenvecs": eigenvecs,
                "eigenvals": eigenvals
            }

        def np2py(obj):
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            elif np.isscalar(obj):  # 包括 np.int32, np.float64 等
                return obj.item()
            else:
                return obj  # 已经是 Python 类型

        tum_feat = {k: np2py(obj) for k, obj in tum_feat.items()}
        self.tum_feat = tum_feat

        return self.tum_id_mat, self.tum_feat

    def get_tum_feat_by_pos(self, pos):
        tum_id_mat, tum_feat = self.getin_tum_feat()
        tum_id = int(tum_id_mat[pos[0], pos[1], pos[2]])
        return tum_feat.get(tum_id, None)
    
    # 这些放射学特征由于要输入图像，但这个类不想存储图像，所以一切都实时计算
    def get_radiomics_features_by_pos(self, image, pos):
        label_vss = self.get_label_vss()
        label_tum = self.get_label_tum()
        if label_vss[pos[0], pos[1], pos[2]] > 0:
            edg_info = self.get_edg_by_pos(pos)
            if edg_info is None:
                return None
            eoid, eid, skel, edg = edg_info["eoid"], edg_info["eid"], edg_info["skel"], edg_info["edg"]

            # 获取边的吸附掩码
            skel_ads_mat = self.getin_skel_ads_mat()
            edg_ads_mask = np.where(skel_ads_mat == eoid + 1, 1, 0).astype(self.INT_TYPE)
            mask = edg_ads_mask
            return get_radiomics_features(image, mask, spacing=self.spacing)
        
        elif label_tum[pos[0], pos[1], pos[2]] > 0:
            tum_id = self.tum_id_mat[pos[0], pos[1], pos[2]]
            mask = np.where(self.tum_id_mat == tum_id, 1, 0).astype(bool)
            return get_radiomics_features(image, mask, spacing=self.spacing)

        
