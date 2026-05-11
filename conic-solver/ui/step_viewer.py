from PyQt6.QtWidgets import QScrollArea, QVBoxLayout, QLabel, QWidget
from PyQt6.QtCore import Qt
from ui.latex_renderer import render_steps_to_pixmaps

class StepViewer(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        container = QWidget()
        self.layout = QVBoxLayout(container)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setWidget(container)

    def display_steps(self, steps: list):
        # 清除旧内容
        while self.layout.count():
            item = self.layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        pixmaps = render_steps_to_pixmaps(steps)
        for i, pix in enumerate(pixmaps):
            label = QLabel()
            label.setPixmap(pix)
            label.setAlignment(Qt.AlignmentFlag.AlignLeft)
            self.layout.addWidget(label)