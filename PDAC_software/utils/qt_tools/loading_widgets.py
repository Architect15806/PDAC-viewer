from PyQt6.QtWidgets import QLabel
from PyQt6.QtGui import QMovie
from PyQt6.QtCore import Qt


class LoadingWidget(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # self.setFixedSize(24, 24)
        
        # 加载 GIF
        self.movie = QMovie("resources\loading.gif")  # 替换为你的路径
        self.setMovie(self.movie)
        self.movie.start()

    def start(self):
        self.movie.start()
        self.show()

    def stop(self):
        self.movie.stop()
        self.hide()