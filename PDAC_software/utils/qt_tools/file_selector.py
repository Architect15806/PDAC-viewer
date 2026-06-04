from PyQt6.QtWidgets import QFileDialog

def select_nii_file(parent, directory=""):
    # 弹出文件选择对话框
    file_path, _ = QFileDialog.getOpenFileName(
        parent=parent,
        caption="选择 .nii.gz 图像文件",
        directory=directory,                # 起始目录（空表示默认）
        filter="NIfTI Files (*.nii *.nii.gz)"     # 文件过滤器
    )
    return file_path


def select_directory(parent, directory=""):
    """选择目录（文件夹）"""
    folder_path = QFileDialog.getExistingDirectory(
        parent=parent,
        caption="选择目录",
        directory=directory  # 起始目录
    )
    return folder_path