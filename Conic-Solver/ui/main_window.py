from PyQt6.QtWidgets import (
    QMainWindow, QHBoxLayout, QVBoxLayout, QWidget, QSplitter,
    QPushButton, QLabel, QStatusBar, QComboBox, QLineEdit
)
from PyQt6.QtCore import Qt
from core.solver import GeometrySolver
from core.step_generator import StepRecorder
from ui.input_panel import InputPanel
from ui.canvas import PlotCanvas
from ui.step_viewer import StepViewer
from core.solver_thread import SolverThread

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
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setEnabled(False)
        nav_layout.addWidget(self.cancel_btn)
        nav_layout.addWidget(self.prev_btn)
        nav_layout.addWidget(self.next_btn)
        nav_layout.addWidget(self.solution_label)
        nav_layout.addStretch()
        bottom_layout.addLayout(nav_layout)

        self.progress_label = QLabel("")
        bottom_layout.addWidget(self.progress_label)

        # ----- 目标计算区 -----
        target_group_layout = QHBoxLayout()
        target_group_layout.addWidget(QLabel("计算目标:"))

        self.target_type_combo = QComboBox()
        self.target_type_combo.addItems([
            "自定义表达式",
            "两点距离",
            "直线斜率",
            "两直线夹角",
            "点到直线距离"
        ])
        target_group_layout.addWidget(self.target_type_combo)

        # 动态选择器容器
        self.target_select_layout = QHBoxLayout()
        target_group_layout.addLayout(self.target_select_layout)

        self.calc_target_btn = QPushButton("计算")
        self.calc_target_btn.clicked.connect(self.on_calc_target)
        target_group_layout.addWidget(self.calc_target_btn)

        self.target_result_label = QLabel("结果: ")
        target_group_layout.addWidget(self.target_result_label)
        target_group_layout.addStretch()

        bottom_layout.addLayout(target_group_layout)

        # 初始化目标选择器
        self.update_target_selectors()
        self.target_type_combo.currentIndexChanged.connect(self.update_target_selectors)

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
        if hasattr(self, 'solver_thread') and self.solver_thread.isRunning():
            return  # 已有求解进行中
        if not self.solver.constraints:
            self.statusBar.showMessage("请先添加约束", 3000)
            return

        self.solutions = []
        self.recorder.clear()
        self.solver_thread = SolverThread(self.solver)
        self.solver_thread.progress.connect(self.on_solve_progress)
        self.solver_thread.finished.connect(self.on_solve_finished)
        self.solver_thread.error.connect(self.on_solve_error)
        self.cancel_btn.setEnabled(True)
        self.cancel_btn.clicked.connect(self.solver_thread.cancel)
        self.solve_btn.setEnabled(False)
        self.solver_thread.start()

    def on_solve_progress(self, msg):
        self.progress_label.setText(msg)

    def on_solve_finished(self, solutions, recorder):
        self.solutions = solutions
        self.recorder = recorder
        self.solver_thread = None
        self.cancel_btn.setEnabled(False)
        self.solve_btn.setEnabled(True)
        self.progress_label.setText("")
        self.update_display()

    def on_solve_error(self, err_msg):
        self.progress_label.setText("")
        self.statusBar.showMessage(err_msg, 5000)
        self.solutions = []
        self.recorder.clear()
        self.solver_thread = None
        self.cancel_btn.setEnabled(False)
        self.solve_btn.setEnabled(True)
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

    def update_target_selectors(self):
        # 清除旧的动态控件
        while self.target_select_layout.count():
            item = self.target_select_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        target_type = self.target_type_combo.currentText()
        obj_names = list(self.solver.objects.keys())

        if target_type == "两点距离":
            self.target_select_layout.addWidget(QLabel("点1:"))
            self.target_p1_combo = QComboBox()
            self.target_p1_combo.addItems(obj_names)
            self.target_select_layout.addWidget(self.target_p1_combo)
            self.target_select_layout.addWidget(QLabel("点2:"))
            self.target_p2_combo = QComboBox()
            self.target_p2_combo.addItems(obj_names)
            self.target_select_layout.addWidget(self.target_p2_combo)

        elif target_type == "直线斜率":
            self.target_select_layout.addWidget(QLabel("直线:"))
            self.target_line_combo = QComboBox()
            self.target_line_combo.addItems(obj_names)
            self.target_select_layout.addWidget(self.target_line_combo)

        elif target_type == "两直线夹角":
            self.target_select_layout.addWidget(QLabel("直线1:"))
            self.target_l1_combo = QComboBox()
            self.target_l1_combo.addItems(obj_names)
            self.target_select_layout.addWidget(self.target_l1_combo)
            self.target_select_layout.addWidget(QLabel("直线2:"))
            self.target_l2_combo = QComboBox()
            self.target_l2_combo.addItems(obj_names)
            self.target_select_layout.addWidget(self.target_l2_combo)

        elif target_type == "点到直线距离":
            self.target_select_layout.addWidget(QLabel("点:"))
            self.target_p_combo = QComboBox()
            self.target_p_combo.addItems(obj_names)
            self.target_select_layout.addWidget(self.target_p_combo)
            self.target_select_layout.addWidget(QLabel("直线:"))
            self.target_l_combo = QComboBox()
            self.target_l_combo.addItems(obj_names)
            self.target_select_layout.addWidget(self.target_l_combo)

        elif target_type == "自定义表达式":
            self.target_select_layout.addWidget(QLabel("表达式:"))
            self.target_expr_edit = QLineEdit()
            self.target_expr_edit.setPlaceholderText("例如 P.x + L.k")
            self.target_select_layout.addWidget(self.target_expr_edit)

    def on_calc_target(self):
        if not self.solutions:
            self.target_result_label.setText("请先求解")
            return
        sol = self.solutions[self.current_solution_index]
        target_type = self.target_type_combo.currentText()

        try:
            from core.target import (distance_expr, slope_expr, angle_between_expr,
                                     point_to_line_distance_expr)
            expr = None
            if target_type == "自定义表达式":
                expr_text = self.target_expr_edit.text().strip()
                if not expr_text:
                    self.target_result_label.setText("请输入表达式")
                    return
                # 创建一个包含对象属性的命名空间
                local_vars = {}
                for name, obj in self.solver.objects.items():
                    # 将对象本身放入，以及它的属性
                    local_vars[name] = obj
                    if isinstance(obj, Point):
                        local_vars[f"{name}.x"] = obj.x
                        local_vars[f"{name}.y"] = obj.y
                    elif isinstance(obj, Line):
                        # 提取斜率等
                        x_sym, y_sym = sp.symbols('x y')
                        k = slope_expr(obj, x_sym, y_sym)
                        local_vars[f"{name}.k"] = k
                        # 截距 b 较复杂，暂不暴露，可后续扩展
                # 使用 sympy 解析表达式
                expr = sp.sympify(expr_text, locals=local_vars)
            elif target_type == "两点距离":
                p1 = self.solver.objects[self.target_p1_combo.currentText()]
                p2 = self.solver.objects[self.target_p2_combo.currentText()]
                expr = distance_expr(p1, p2)
            elif target_type == "直线斜率":
                line = self.solver.objects[self.target_line_combo.currentText()]
                x_sym, y_sym = sp.symbols('x y')
                expr = slope_expr(line, x_sym, y_sym)
            elif target_type == "两直线夹角":
                l1 = self.solver.objects[self.target_l1_combo.currentText()]
                l2 = self.solver.objects[self.target_l2_combo.currentText()]
                expr = angle_between_expr(l1, l2)
            elif target_type == "点到直线距离":
                p = self.solver.objects[self.target_p_combo.currentText()]
                l = self.solver.objects[self.target_l_combo.currentText()]
                expr = point_to_line_distance_expr(p, l)
            else:
                self.target_result_label.setText("未知目标类型")
                return

            # 代入当前解
            if expr is not None:
                # 先代入解
                substituted = expr.subs(sol)
                # 数值化
                try:
                    value = float(sp.N(substituted))
                    self.target_result_label.setText(f"结果: {value:.6g}")
                except:
                    self.target_result_label.setText(f"结果: {substituted}")
                # 可选：记录步骤
                self.recorder.add_step(f"计算目标 ({target_type}): {expr} = {substituted}")
        except Exception as e:
            self.target_result_label.setText(f"错误: {str(e)}")