import json
import numpy as np
from typing import List, Dict, Set, Tuple, Optional, Union
from collections import defaultdict

from .log_manager import Logger
from .algo_basic import Constants

class Vertex(Constants):
    """表示骨架中的一个点"""
    
    def __init__(self, pos, radius, idx):
        self.pos = pos              # (z, x, y) 坐标
        self.radius = radius        # 该点处的半径
        self.idx = idx              # 在骨架中的索引

        self.connect_edg: Set['Edge'] = set()  # 连接到该点的边集合
        self.connect_vtx: Set['Vertex'] = set()  # 直接连接的相邻点集合

    def to_dict(self):
        data = {
            'pos': [int(self.pos[i]) for i in range(len(self.pos))],
            'radius': float(self.radius),
            'idx': int(self.idx),
            'connect_edg': [int(edg.idx) for edg in self.connect_edg],
            'connect_vtx': [int(vtx.idx) for vtx in self.connect_vtx]
        }
        # for key, value in data.items():
        #     print(key, type(value))
        return data

    def add_connected_edge(self, edge: 'Edge'):
        """添加连接到此顶点的边（单向）"""
        self.connect_edg.add(edge)

    def remove_connected_edge(self, edge: 'Edge'):
        """删除连接到此顶点的边（单向）"""
        if edge in self.connect_edg:
            self.connect_edg.remove(edge)

    def add_connected_vertex(self, vertex: 'Vertex'):
        """添加直接连接的相邻顶点（双向）"""
        if vertex != self:
            self.connect_vtx.add(vertex)
            vertex.connect_vtx.add(self)

    def remove_connected_vertex(self, vertex: 'Vertex'):
        """删除直接连接的相邻顶点（双向）"""
        if vertex in self.connect_vtx:
            self.connect_vtx.remove(vertex)
        if self in vertex.connect_vtx:
            vertex.connect_vtx.remove(self)

    @property
    def is_end(self):
        return len(self.connect_vtx) == 1
    
    @property
    def is_crs(self):
        return len(self.connect_vtx) > 2
    
    @property
    def degree(self):
        return len(self.connect_vtx)
    
    def __str__(self):
        type_str = 'E' if self.is_end else 'C' if self.is_crs else 'N'
        return (f"Vertex({type_str}) {self.idx} at {self.pos}, r={self.radius:.3f}, "
                f"v=[{', '.join(str(vtx.idx) for vtx in list(self.connect_vtx))}], "
                f"e=[{', '.join(str(edg.idx) for edg in list(self.connect_edg))}]")


class Edge(Constants):
    """表示骨架中的一个边（路径）"""
    
    def __init__(self, idx: int, vertices_list: List[Vertex]):
        assert len(vertices_list) >= 2, f"An edge must have at least two vertices, but got {len(vertices_list)}"
        self.idx = idx                                      # 边的索引
        self.vtx: List[Vertex] = vertices_list              # 该边上的所有点
        self.ends = (vertices_list[0], vertices_list[-1])   # 两端点
        self.connections: Set['Edge'] = set()               # 与该边直接连接的其他边
        
        # 将该边添加到路径上所有点的连接边集合中
        for vertex in vertices_list:
            vertex.add_connected_edge(self)
        
        # 将路径上相邻的点互相连接
        for i in range(len(vertices_list) - 1):
            vertices_list[i].add_connected_vertex(vertices_list[i + 1])

    def to_dict(self):
        return {
            'idx': int(self.idx),
            'vtx': [int(vtx.idx) for vtx in self.vtx],
            'connections': [int(edg.idx) for edg in self.connections]
        }

    def add_connection(self, edge):
        """添加与该边连接的其他边"""
        if edge != self:  # 不连接自己
            self.connections.add(edge)
            edge.connections.add(self)  # 双向连接

    def remove_connection(self, edge):
        """删除与该边连接的其他边"""
        if edge in self.connections:
            self.connections.remove(edge)
        if self in edge.connections:
            edge.connections.remove(self)  # 双向删除

    def __str__(self):
        return f'Edge {self.idx}: {len(self.vtx)} vertices, connected with {[e.idx for e in self.connections]}'
    
    def __len__(self):
        return len(self.vtx)


class Skeleton(Constants):
    """表示一个完整的骨架结构"""
    
    def __init__(self, vertices, radius, edges, shape, log=None):
        """
        初始化骨架
        
        Args:
            vertices: (N, 3) 形状的顶点坐标数组
            radius: (N,) 形状的半径数组
            edges: (M, 2) 形状的边连接数组（相邻点之间的连接）
            shape: (Z, Y, X) 形状的数组的形状
        """
        self.log = log if log else Logger(enable=True)

        self.vtx: Dict[int, Vertex] = {}    # 所有点，以 id 为键
        self.edg: Dict[int, Edge] = {}      # 所有边，以 id 为键
        self.cross_vtx: List[Vertex] = []   # 交叉点列表
        self.shape = shape

        self.next_vid, self.next_eid = 0, 0
        
        self._init_vtx(vertices, radius)  # 创建顶点对象
        
        self._init_edg(edges)  # 分析拓扑结构并创建长路径边

        self.log.info(self.check_structure())

    def save_json(self, save_path):
        data = {
            # vtx 和 edg 里存对象的字典，其他存 idx
            'vtx': {idx: vtx.to_dict() for idx, vtx in self.vtx.items()},
            'edg': {idx: edg.to_dict() for idx, edg in self.edg.items()},
            'cross_vtx_idx': [int(vtx.idx) for vtx in self.cross_vtx],
            'shape': self.shape,
            'next_vid': int(self.next_vid),
            'next_eid': int(self.next_eid)
        }
        json.dump(data, open(save_path, 'w'), indent=4)
    
    @classmethod
    def load_json(cls, load_path, log=None):
        data = json.load(open(load_path, 'r'))
        skeleton = cls.__new__(cls)
        skeleton.log = log if log else Logger(enable=True)
        skeleton.vtx, skeleton.edg = {}, {}

        for idx, vtx_data in data['vtx'].items():
            vtx = Vertex.__new__(Vertex)
            vtx.pos = tuple(vtx_data['pos'])
            vtx.radius = vtx_data['radius']
            vtx.idx = vtx_data['idx']
            skeleton.vtx[int(idx)] = vtx

        for idx, edg_data in data['edg'].items():
            edg = Edge.__new__(Edge)
            edg.idx = edg_data['idx']
            skeleton.edg[int(idx)] = edg
        
        for idx, vtx_data in data['vtx'].items():
            vertex = skeleton.vtx[int(idx)]
            vertex.connect_edg = [skeleton.edg[i] for i in vtx_data['connect_edg']]
            vertex.connect_vtx = [skeleton.vtx[i] for i in vtx_data['connect_vtx']]

        for idx, edg_data in data['edg'].items():
            edge = skeleton.edg[int(idx)]
            edge.vtx = [skeleton.vtx[i] for i in edg_data['vtx']]
            edge.ends = (edge.vtx[0], edge.vtx[1])
            edge.connections = [skeleton.edg[i] for i in edg_data['connections']]

        # skeleton.cross_vtx = [skeleton.vtx[i] for i in data['cross_vtx_idx']]
        skeleton.shape = data['shape']
        skeleton.next_vid = data['next_vid']
        skeleton.next_eid = data['next_eid']
        return skeleton
        


    def __str__(self):
        return f'Skeleton: {len(self.vtx)} vertices, {len(self.edg)} long edges, {len(self.cross_vtx)} cross points'

    def __len__(self):
        return len(self.vtx)

    def _init_vtx(self, vertices, radius):
        """创建顶点对象"""
        for pos, r in zip(vertices, radius):
            self.vtx[self.next_vid] = Vertex(pos=tuple(pos), radius=r, idx=self.next_vid)
            self.next_vid += 1

    def _init_edg(self, edges):
        """分析拓扑结构并创建长路径边"""
        # 构建邻接表
        # adj_dict 是一个字典，以顶点 id 作为键，以该顶点所连接的顶点 id 构成的集合为值
        adj_dict = defaultdict(set)

        for edge in edges:
            v1, v2 = edge[0], edge[1]
            adj_dict[v1].add(v2)
            adj_dict[v2].add(v1)
        
        # 计算每个顶点的度数（连接的边数）
        degree_dict = {}
        for vid in self.vtx.keys():
            degree_dict[vid] = len(adj_dict[vid])
            vtx = self.vtx[vid]
            
            if degree_dict[vid] > 2:
                # 度数大于2的是交叉点
                self.cross_vtx.append(vtx)
        
        # 找到所有需要作为路径端点的顶点（端点或交叉点）
        end_vid_set = set()
        for vid, degree in degree_dict.items():
            if degree == 1 or degree > 2:  # 端点或交叉点
                end_vid_set.add(vid)
        
        # 创建长路径
        visited_edg_set = set()
        
        # 遍历所有边，从端点或交叉点开始追踪路径
        for start_vid in end_vid_set:
            # 遍历从这个起点出发的所有可能路径
            for neighbor_vid in adj_dict[start_vid]:
                if (start_vid, neighbor_vid) in visited_edg_set or (neighbor_vid, start_vid) in visited_edg_set:
                    continue
                
                # 追踪从这个边开始的完整路径
                path_vid_list = self._trace_path(start_vid, neighbor_vid, adj_dict, visited_edg_set, end_vid_set, degree_dict)
                
                if len(path_vid_list) >= 2:  # 至少包含两个点
                    path_vtx_list = [self.vtx[vid] for vid in path_vid_list]
                    self.edg[self.next_eid] = Edge(idx=self.next_eid, vertices_list=path_vtx_list)
                    self.next_eid += 1
        # region 
        # 如果还有孤立的边（两个度数都为2的点之间的边），也要处理
        # 但是按理来说这种情况不应该存在，因为 kimimaro 理应会自动处理这种问题
        # for edge in edges:
        #     v1, v2 = edge[0], edge[1]
        #     if (v1, v2) not in visited_edg_set and (v2, v1) not in visited_edg_set:
        #         # 这是一个孤立的环或者简单路径
        #         path = [v1, v2]
        #         path_vtx_list = [self.vtx[i] for i in path]
        #         edge_obj = Edge(idx=edg_idx, vertices_list=path_vtx_list)
        #         self.edg[edg_idx] = edge_obj
        #         edg_idx += 1
        #         visited_edg_set.add((v1, v2))
        # endregion

        for edge in self.edg.values():
            for end_vtx in edge.ends:
                for connect_edge in end_vtx.connect_edg:
                    edge.add_connection(connect_edge)

    def check_structure(self):

        check_strs = ["检查骨架点结构：", ]
        
        check_strs.append("\t以下顶点不属于任何边：")
        for vtx in self.vtx.values():
            if vtx.connect_edg is None:
                check_strs.append(f"\t\t{vtx}")

        check_strs.append("\t以下顶点未连接到任何其他点，孤立：")
        for vtx in self.vtx.values():
            if vtx.connect_vtx is None:
                check_strs.append(f"\t\t{vtx}")

        check_strs.append("检查骨架边结构：")

        check_strs.append("\t以下边的点数量错误：")
        for edge in self.edg.values():
            if len(edge.vtx) < 2:
                check_strs.append(f"\t\t{edge}")

        check_strs.append("\t以下边未连接到任何其他边：")
        for edge in self.edg.values():
            if len(edge.connections) == 0:
                check_strs.append(f"\t\t{edge}")
                
        check_strs.append("\t以下边的端点信息与连接信息不符：")
        for edge in self.edg.values():
            for vtx in edge.ends:
                for connect_edge in vtx.connect_edg:
                    if connect_edge != edge:
                        if connect_edge not in edge.connections:
                            check_strs.append(f"\t\t{edge}")

        check_strs.append("\t以下边的端点信息错误：")
        for edge in self.edg.values():
            for vtx in edge.ends:
                if not (vtx.is_end or vtx.is_crs):
                    check_strs.append(f"\t\t{edge}")

        check_strs.append("\t以下边的非端点信息错误：")
        for edge in self.edg.values():
            for i in range(1, len(edge) - 1):
                vtx = edge.vtx[i]
                if vtx.degree != 2:
                    check_strs.append(f"\t\t{edge}")
                    check_strs.append(f"\t\t\t{vtx}")

        return "\n".join(check_strs)
                
    def _trace_path(self, start_vid, next_vid, adj_dict, visited_edg_set, end_vid_set, degree_dict):
        """追踪从给定边开始的完整路径"""
        path = [start_vid, next_vid]
        visited_edg_set.add((start_vid, next_vid))
        visited_edg_set.add((next_vid, start_vid))
        
        curr_id = next_vid
        prev_id = start_vid
        
        while True:
            # 获取当前点的邻居 neighbor_ids，包含除了前导点 prev 外的所有邻居点的 id
            neighbor_ids = [n for n in adj_dict[curr_id] if n != prev_id]
            
            # 如果没有其他邻居，或者下一个点是路径端点，则结束
            if len(neighbor_ids) == 0 or curr_id in end_vid_set:
                break
            
            # 如果只有一个邻居，且该邻居度数为2（在路径中间），继续追踪
            if len(neighbor_ids) == 1 and degree_dict[neighbor_ids[0]] == 2:
                next_id = neighbor_ids[0]
                path.append(next_id)
                visited_edg_set.add((curr_id, next_id))
                visited_edg_set.add((next_id, curr_id))
                prev_id = curr_id
                curr_id = next_id
            # 如果有多个邻居，但其中一个不是我们来的方向，说明是分支点
            elif len(neighbor_ids) > 1 or neighbor_ids[0] in end_vid_set:
                next_id = neighbor_ids[0]
                path.append(next_id)
                visited_edg_set.add((curr_id, next_id))
                visited_edg_set.add((next_id, curr_id))
                prev_id = curr_id
                curr_id = next_id
                break  # 到达分支点或交叉点，路径结束
            else:
                break
        
        return path

    def get_vertex(self, v: Union[int, Vertex]) -> Vertex:
        """根据索引获取顶点"""
        assert isinstance(v, (int, Vertex)), f"v should be int or Vertex, but got {type(v)}"
        if isinstance(v, Vertex):
            return v
        else:
            return self.vtx.get(v)

    def get_edge(self, e: Union[int, Edge]) -> Edge:
        """根据索引获取边"""
        assert isinstance(e, (int, Edge)), f"v should be int or Edge, but got {type(e)}"
        if isinstance(e, Edge):
            return e
        else:
            return self.edg.get(e)

    def get_skel_mask(self) -> np.ndarray:
        """获取骨架掩码"""
        mask = np.zeros(self.shape, dtype=self.INT_TYPE)
        for v in self.vtx.values():
            mask[v.pos] = 1
        return mask
    
    def get_skel_mask_with_eid(self) -> np.ndarray:
        """获取骨架掩码，注意，这里的 eid 为了显示在掩码中，都是做了 +1 处理的"""
        mask = np.zeros(self.shape, dtype=self.INT_TYPE)
        for v in self.vtx.values():
            mask[v.pos] = list(v.connect_edg)[0].idx + 1
        return mask

    def remove_edg(self, e: Union[int, Edge]):
        """删除边"""
        edg = self.get_edge(e)
        eid = edg.idx

        self.log.info(f"正在删除边 {eid}, 从 {edg.ends[0].idx}:d={edg.ends[0].degree} 到 {edg.ends[1].idx}:d={edg.ends[1].degree}")

        plain_vtx_list = [edg.vtx[i] for i in range(1, len(edg) - 1)]
        ends_vtx_list = [edg.vtx[0], edg.vtx[-1]]

        # 这里要保证两个端点已经把这条边上相邻的点删掉了
        edg.vtx[0].remove_connected_vertex(edg.vtx[1])
        edg.vtx[-1].remove_connected_vertex(edg.vtx[-2])

        # for vtx in plain_vtx_list:
        #     # 只是确保一下没有边再记得这个点了，按理来说这时候没有其他边的连接，其实可以不做
        #     assert vtx.degree == 2 and len(vtx.connect_edg) == 1, f"The vertex degree is not 2, {vtx.degree}, {len(vtx.connect_edg)}"
        
        # 删除边的内部非端点的点
        for vtx in plain_vtx_list:
            # 与其他连接的点互删
            for conn_vtx in list(vtx.connect_vtx):
                vtx.remove_connected_vertex(conn_vtx)
            self.vtx.pop(vtx.idx, None)  # 从骨架中删除该点
        
        # 删除边的内部是端点的点
        post_vtx_list = []  # 受到删除影响的点需要做额外的后处理，暂存
        for vtx in ends_vtx_list:
            # assert vtx.degree == 1 or vtx.degree > 2, "Fatal error in [remove_edg] - 1: The vertex degree is not 2"
            # 注意，这时候两个端点与内部点的连接已经断开
            if vtx.degree == 0:
                self.vtx.pop(vtx.idx, None)  # 从骨架中删除该点
            else:
                # 这个端点由于连接到了其他的边，所以保持存在，但要删掉与被删除的边的连接
                vtx.remove_connected_edge(edg)
                post_vtx_list.append(vtx)

        

        # 从边的维度上清理所有与该边的连接
        for conn_edg in list(edg.connections):
            edg.remove_connection(conn_edg)  # 这里是双向删除

        # 清空删除边对所有点的引用
        edg.vtx = []
        
        # 从骨架中删除边
        self.edg.pop(eid, None)

        # 如果删除一条边导致两条边合并，则执行边合并处理
        # TODO: 以后要加一个检测闭环的功能
        for vtx in post_vtx_list:
            if vtx.degree == 2:
                self._merge_edg(joint_vtx=vtx)

    def _merge_edg(self, joint_vtx):
        """当一条边被删除，导致剩下的相连的两条边之间实际上没有分支点时，将这两条边合并"""
        self.log.info(f"\t关节点 {joint_vtx.idx} 的度为 {joint_vtx.degree}")
        assert joint_vtx.degree == 2, \
            f"Fatal error in [_merge_edg] - 1: The joint vertex degree is not 2 but {joint_vtx.degree}"
        
        mrg_edg_list = list(joint_vtx.connect_edg)
        assert len(mrg_edg_list) == 2, \
            f"Fatal error in [_merge_edg] - 2: The joint vertex not connect 2 edges but {len(mrg_edg_list)}"

        # 合并后它们的新的 id 为较小的那个
        new_eid = min(mrg_edg_list[0].idx, mrg_edg_list[1].idx)

        # 决定新的点序列顺序
        new_vtx_list = []  # ......vtx...... 新的顺序将 joint_vtx 放到中间
        assert joint_vtx in [mrg_edg_list[0].vtx[0], mrg_edg_list[0].vtx[-1]], \
            f"Fatal error in [_merge_edg] - 3: The joint vertex is not in the ends"
        if mrg_edg_list[0].vtx[0] == joint_vtx:
            new_vtx_list.extend(mrg_edg_list[0].vtx[::-1])
        elif mrg_edg_list[0].vtx[-1] == joint_vtx:
            new_vtx_list.extend(mrg_edg_list[0].vtx)
        
        assert joint_vtx in [mrg_edg_list[1].vtx[0], mrg_edg_list[1].vtx[-1]], \
            f"Fatal error in [_merge_edg] - 4: The joint vertex is not in the ends"
        if mrg_edg_list[1].vtx[0] == joint_vtx:
            new_vtx_list.extend(mrg_edg_list[1].vtx)
        elif mrg_edg_list[1].vtx[-1] == joint_vtx:
            new_vtx_list.extend(mrg_edg_list[1].vtx[::-1])
        

        # # 检测环路产生，如果是环路，则删除环路点，并取消合并
        # # 思考：如果原来不是环路，这里为什么会产生环路？
        # if new_vtx_list[0] == new_vtx_list[-1]:
        #     pass
        
        # 创建新的边
        new_edg = Edge(idx=new_eid, vertices_list=new_vtx_list)

        self.log.info(f"\t将边 {mrg_edg_list[0].idx} 和 {mrg_edg_list[1].idx} 合并到边 {new_eid}")

        # 删除被合并的边
        for mrg_edg in mrg_edg_list:
            # 点层面的关系都不用动，只需要修改点与边的从属关系
            for mrg_vtx in mrg_edg.vtx:
                mrg_vtx.remove_connected_edge(mrg_edg)
                mrg_vtx.add_connected_edge(new_edg)

            # 建立原连接的边与新边的双向连接
            for conn_edg in list(mrg_edg.connections):
                if conn_edg not in mrg_edg_list:
                    conn_edg.remove_connection(mrg_edg)
                    conn_edg.add_connection(new_edg)

        
        # 在骨架中添加新的边，删除被合并的边
        self.edg.pop(mrg_edg_list[0].idx, None)
        self.edg.pop(mrg_edg_list[1].idx, None)
        self.edg[new_eid] = new_edg
        
    def compress_vid(self):
        new_vtx_dict = {}
        new_vid = 0
        for vtx in self.vtx.values():
            vtx.idx = new_vid
            new_vtx_dict[new_vid] = vtx
            new_vid += 1
        self.vtx = new_vtx_dict
        self.next_vid = new_vid

    def compress_eid(self):
        new_edg_dict = {}
        new_eid = 0
        for edg in self.edg.values():
            edg.idx = new_eid
            new_edg_dict[new_eid] = edg
            new_eid += 1
        self.edg = new_edg_dict
        self.next_eid = new_eid
  
    def optim_remove_short_end_edg(self, min_len: int):
        """移除长度小于 min_len 的一端悬空的边"""
        removed_edg_num = 1
        while removed_edg_num > 0:
            # 从小到大排序边
            eid_list = sorted(self.edg, key=lambda k: len(self.edg[k]))

            v_num_1, e_num_1 = len(self.vtx), len(self.edg)
            for eid in eid_list:
                edg = self.get_edge(eid)
                if edg:  # 一定要这么写，因为在删除边的过程中可能导致一些边被连带删除或合并
                    if edg.ends[0].is_end or edg.ends[1].is_end:
                        if len(edg) < min_len:
                            self.remove_edg(edg)
                            # if self.DEBUG:
                            #     print(self.check_structure())

            v_num_2, e_num_2 = len(self.vtx), len(self.edg)            
            
            # 附带删除可能两端悬空的边
            for eid in list(self.edg.keys()):
                edg = self.get_edge(eid)
                if edg:  # 一定要这么写，因为在删除边的过程中可能导致一些边被连带删除或合并
                    if edg.ends[0].is_end and edg.ends[1].is_end:
                        self.remove_edg(edg)

            v_num_3, e_num_3 = len(self.vtx), len(self.edg)

            removed_edg_num = e_num_1 - e_num_3

        self.compress_vid()
        self.compress_eid()