from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem
from PyQt6.QtCore import Qt
import numpy as np

def data2str(x): 
    x_ = x.item() if isinstance(x, np.ndarray) else x
    if isinstance(x_, float): return f"{x_:.2f}"
    elif isinstance(x_, int): return str(x_)
    elif isinstance(x_, str): return x_
    else: 
        return "N/A"

def make_asp_data(feat_dict, keys_map):
    """用于制作分布于三个轴的表格数据"""
    
    data_list = []
    for key in keys_map:
        data_list.append([key[1], 
                          data2str(feat_dict["z"][key[0]]), 
                          data2str(feat_dict["x"][key[0]]), 
                          data2str(feat_dict["y"][key[0]])])
    return data_list

def make_ova_data(feat_dict, keys_map):
    """用于制作全局统一的表格数据"""
    data_list = []
    for key in keys_map:
        data_list.append([key[1], data2str(feat_dict[key[0]])])
    return data_list

def setup_table(table: QTableWidget, data, headers=None):
        table.show()
        # 设置行列数
        table.setRowCount(len(data))
        table.setColumnCount(len(headers))

        # 设置表头
        if headers:
            table.setHorizontalHeaderLabels(headers)
        else:
            table.horizontalHeader().setVisible(False)

        # 填充数据
        for row_idx, row_data in enumerate(data):
            for col_idx, cell_text in enumerate(row_data):
                item = QTableWidgetItem(str(cell_text))
                
                # 关键：设置为只读 + 不可选中
                item.setFlags(
                    Qt.ItemFlag.ItemIsEnabled  # 允许显示（必须）
                    # 注意：不要加 ItemIsSelectable 或 ItemIsEditable
                )
                item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(row_idx, col_idx, item)
        
        # === 全局禁用交互 ===
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)  # 禁止编辑
        # table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)  # 禁止选中
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # 移除焦点框

        # 可选：自动调整列宽
        table.resizeColumnsToContents()
        table.resizeRowsToContents()