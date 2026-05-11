from PyQt6.QtWidgets import (
    QMainWindow, QHBoxLayout, QVBoxLayout, QWidget, QSplitter,
    QPushButton, QLabel, QStatusBar
)
from PyQt6.QtCore import Qt
from core.solver import GeometrySolver
from core.step_generator import StepRecorder
from ui.input_panel import InputPanel
from ui.canvas import PlotCanvas
from ui.step_viewer import StepViewer

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("圆锥曲线求解器")
        self.solver = GeometrySolver()
        self.recorder = StepRecorder()
        self.current_solution_index = 0
        self.solutions = []

        # 主分割器：左输入，右画布
        self.input_panel = InputPanel(self.solver)
        self.canvas = PlotCanvas()
        left_right_splitter = QSplitter(Qt.Orientation.Horizontal)
        left_right_splitter.addWidget(self.input_panel)
        left_right_splitter.addWidget(self.canvas)
        left_right_splitter.setStretchFactor(0, 1)  # 输入区权重稍低，但仍可拖动
        left_right_splitter.setStretchFactor(1, 1)

        # 底部：步骤显示 + 解切换按钮（放入一个容器）
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        self.step_viewer = StepViewer()
        bottom_layout.addWidget(self.step_viewer)

        nav_layout = QHBoxLayout()
        self.prev_btn = QPushButton("上一解")
        self.next_btn = QPushButton("下一解")
        self.solve_btn = QPushButton("求解")
        self.solution_label = QLabel("未求解")
        nav_layout.addWidget(self.solve_btn)
        nav_layout.addWidget(self.prev_btn)
        nav_layout.addWidget(self.next_btn)
        nav_layout.addWidget(self.solution_label)
        nav_layout.addStretch()
        bottom_layout.addLayout(nav_layout)

        # 垂直分割器：上（输入+画布），下（步骤+按钮）
        top_bottom_splitter = QSplitter(Qt.Orientation.Vertical)
        top_bottom_splitter.addWidget(left_right_splitter)
        top_bottom_splitter.addWidget(bottom_widget)
        top_bottom_splitter.setStretchFactor(0, 3)  # 上部占较多空间
        top_bottom_splitter.setStretchFactor(1, 1)  # 步骤区域可伸缩

        self.setCentralWidget(top_bottom_splitter)

        # 信号连接
        self.solve_btn.clicked.connect(self.on_solve)
        self.prev_btn.clicked.connect(self.on_prev_solution)
        self.next_btn.clicked.connect(self.on_next_solution)

        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)

        self.update_nav_buttons()

    def on_solve(self):
        """触发求解"""
        if not self.solver.constraints:
            self.statusBar.showMessage("请先添加约束", 3000)
            return
        self.recorder.clear()
        try:
            self.solutions = self.solver.solve(self.recorder)
        except Exception as e:
            self.statusBar.showMessage(f"求解失败: {str(e)}")
            self.solutions = []
        self.current_solution_index = 0
        self.update_display()

    def update_display(self):
        """更新图形、步骤、按钮状态"""
        self.update_nav_buttons()
        if not self.solutions:
            self.solution_label.setText("无解")
            self.step_viewer.display_steps(self.recorder.get_steps())
            self.canvas.clear_plot()
            self.canvas.canvas.draw()
            self.statusBar.showMessage("求解完成，无解")
            return

        sol = self.solutions[self.current_solution_index]
        # 显示图形
        self.canvas.plot_objects(self.solver.objects, sol)
        # 显示步骤（所有步骤，当前解高亮？目前统一显示所有步骤）
        self.step_viewer.display_steps(self.recorder.get_steps())
        self.solution_label.setText(f"解 {self.current_solution_index+1}/{len(self.solutions)}")
        self.statusBar.showMessage("求解成功", 3000)

    def update_nav_buttons(self):
        enabled = len(self.solutions) > 1
        self.prev_btn.setEnabled(enabled)
        self.next_btn.setEnabled(enabled)

    def on_prev_solution(self):
        if self.solutions:
            self.current_solution_index = (self.current_solution_index - 1) % len(self.solutions)
            self.update_display()

    def on_next_solution(self):
        if self.solutions:
            self.current_solution_index = (self.current_solution_index + 1) % len(self.solutions)
            self.update_display()