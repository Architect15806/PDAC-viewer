from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QSpinBox, QDoubleSpinBox, QCheckBox, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
import sys

class SettingsDialog(QDialog):
    def __init__(self, param_list, parent=None):
        """
        param_list: List of tuples [(name, default_value, type), ...]
        Supported types: str, int, float, bool
        """
        super().__init__(parent)
        self.setWindowTitle("参数设置")
        self.param_list = param_list
        self.widgets = []  # 存储所有输入控件
        
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        
        # 为每个参数创建输入控件
        for name, default_val, dtype in self.param_list:
            row_layout = QHBoxLayout()
            
            # 标签
            label = QLabel(f"{name}:")
            label.setFixedWidth(120)
            row_layout.addWidget(label)
            
            # 根据数据类型创建不同控件
            if dtype == str:
                widget = QLineEdit(str(default_val))
            elif dtype == int:
                widget = QSpinBox()
                widget.setRange(-999999, 999999)
                widget.setValue(int(default_val))
            elif dtype == float:
                widget = QDoubleSpinBox()
                widget.setRange(-999999.0, 999999.0)
                widget.setDecimals(2)
                widget.setValue(float(default_val))
            elif dtype == bool:
                widget = QCheckBox()
                widget.setChecked(bool(default_val))
                widget.setStyleSheet("margin-left: 10px;")  # 对齐
            else:
                # 不支持的类型，回退到文本输入
                widget = QLineEdit(str(default_val))
                QMessageBox.warning(
                    self, "警告", 
                    f"不支持的数据类型: {dtype}，将作为文本处理"
                )
            
            row_layout.addWidget(widget)
            layout.addLayout(row_layout)
            self.widgets.append(widget)
        
        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(ok_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        self.resize(350, len(self.param_list) * 40 + 80)

    def get_values(self):
        """
        返回更新后的参数列表，格式与输入相同: [(name, new_value, type), ...]
        """
        result = []
        for i, (name, _, dtype) in enumerate(self.param_list):
            widget = self.widgets[i]
            
            if dtype == str:
                value = widget.text()
            elif dtype == int:
                value = widget.value()
            elif dtype == float:
                value = widget.value()
            elif dtype == bool:
                value = widget.isChecked()
            else:
                # 回退：尝试转换，失败则保持原值
                try:
                    if dtype == int:
                        value = int(widget.text())
                    elif dtype == float:
                        value = float(widget.text())
                    else:
                        value = widget.text()
                except (ValueError, TypeError):
                    value = self.param_list[i][1]  # 使用默认值
            
            result.append((name, value, dtype))
        
        return result

    def accept(self):
        """可选：添加输入验证"""
        # 这里可以添加全局验证逻辑
        # 例如检查必填项、数值范围等
        super().accept()