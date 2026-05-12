from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QListWidget, QComboBox, QMessageBox, QGroupBox
)
from core.geometry import Point, Line, Conic
from core.parser import parse_equation
from core.constraints import PointOnCurve, TangentLine, DistanceConstraint, ParallelLines, PerpendicularLines, AngleConstraint
import sympy as sp


class InputPanel(QWidget):
    def __init__(self, solver_ref, parent=None):
        super().__init__(parent)
        self.solver = solver_ref  # GeometrySolver 实例
        self.init_ui()

    def init_ui(self):
        main_layout = QHBoxLayout()  # 左右两列的主布局

        # ====== 左列：对象管理 ======
        left_col = QVBoxLayout()
        obj_group = QGroupBox("对象管理")
        obj_layout = QVBoxLayout()

        # 类型选择
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("类型:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["点", "直线", "圆锥曲线"])
        type_layout.addWidget(self.type_combo)
        obj_layout.addLayout(type_layout)

        # 名称和方程
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("名称:"))
        self.name_edit = QLineEdit("P")
        name_layout.addWidget(self.name_edit)
        obj_layout.addLayout(name_layout)

        obj_layout.addWidget(QLabel("方程/坐标:"))
        self.eq_edit = QLineEdit("")
        self.eq_edit.setPlaceholderText("如 x^2/4+y^2/9-1 或 (1,2) 或 y=2*x+1")
        obj_layout.addWidget(self.eq_edit)

        self.add_obj_btn = QPushButton("添加对象")
        self.add_obj_btn.clicked.connect(self.add_object)
        obj_layout.addWidget(self.add_obj_btn)

        # 对象列表
        obj_layout.addWidget(QLabel("已定义对象:"))
        self.obj_list = QListWidget()
        obj_layout.addWidget(self.obj_list)

        # 删除对象按钮
        obj_btn_layout = QHBoxLayout()
        self.del_obj_btn = QPushButton("删除选中对象")
        self.del_obj_btn.clicked.connect(self.delete_object)
        obj_btn_layout.addWidget(self.del_obj_btn)
        obj_btn_layout.addStretch()
        obj_layout.addLayout(obj_btn_layout)

        obj_group.setLayout(obj_layout)
        left_col.addWidget(obj_group)
        main_layout.addLayout(left_col)

        # ====== 右列：约束管理 ======
        right_col = QVBoxLayout()
        cons_group = QGroupBox("约束管理")
        cons_layout = QVBoxLayout()

        cons_layout.addWidget(QLabel("约束类型:"))
        self.cons_combo = QComboBox()
        self.cons_combo.addItems(["点在曲线上", "直线与曲线相切", "两点距离", "两直线平行", "两直线垂直", "两直线夹角"])
        cons_layout.addWidget(self.cons_combo)

        # 动态选择器区域
        self.cons_select_layout = QVBoxLayout()
        cons_layout.addLayout(self.cons_select_layout)

        self.add_cons_btn = QPushButton("添加约束")
        self.add_cons_btn.clicked.connect(self.add_constraint)
        cons_layout.addWidget(self.add_cons_btn)

        # 约束列表
        cons_layout.addWidget(QLabel("已有约束:"))
        self.constraint_list = QListWidget()
        cons_layout.addWidget(self.constraint_list)

        # 删除约束按钮
        del_cons_btn = QPushButton("删除选中约束")
        del_cons_btn.clicked.connect(self.delete_constraint)
        cons_layout.addWidget(del_cons_btn)

        cons_group.setLayout(cons_layout)
        right_col.addWidget(cons_group)
        main_layout.addLayout(right_col)

        # 添加伸缩因子，让左右宽度均匀
        main_layout.setStretch(0, 1)
        main_layout.setStretch(1, 1)

        self.setLayout(main_layout)

        # 更新选择器
        self.cons_combo.currentIndexChanged.connect(self.update_cons_selectors)
        self.update_cons_selectors()

    def update_cons_selectors(self):
        # 清空旧的选择器
        for i in reversed(range(self.cons_select_layout.count())):
            widget = self.cons_select_layout.takeAt(i).widget()
            if widget:
                widget.deleteLater()
        ctype = self.cons_combo.currentText()
        if ctype == "点在曲线上":
            self.cons_select_layout.addWidget(QLabel("点:"))
            self.point_combo = QComboBox()
            self.cons_select_layout.addWidget(self.point_combo)
            self.cons_select_layout.addWidget(QLabel("曲线:"))
            self.curve_combo = QComboBox()
            self.cons_select_layout.addWidget(self.curve_combo)
        elif ctype == "直线与曲线相切":
            self.cons_select_layout.addWidget(QLabel("直线:"))
            self.line_combo = QComboBox()
            self.cons_select_layout.addWidget(self.line_combo)
            self.cons_select_layout.addWidget(QLabel("曲线:"))
            self.curve_combo = QComboBox()
            self.cons_select_layout.addWidget(self.curve_combo)
        elif ctype == "两点距离":
            self.cons_select_layout.addWidget(QLabel("点1:"))
            self.point1_combo = QComboBox()
            self.cons_select_layout.addWidget(self.point1_combo)
            self.cons_select_layout.addWidget(QLabel("点2:"))
            self.point2_combo = QComboBox()
            self.cons_select_layout.addWidget(self.point2_combo)
            self.cons_select_layout.addWidget(QLabel("距离值:"))
            self.dist_edit = QLineEdit()
            self.cons_select_layout.addWidget(self.dist_edit)
        elif ctype == "两直线平行":
            self.cons_select_layout.addWidget(QLabel("直线1:"))
            self.line1_combo = QComboBox()
            self.cons_select_layout.addWidget(self.line1_combo)
            self.cons_select_layout.addWidget(QLabel("直线2:"))
            self.line2_combo = QComboBox()
            self.cons_select_layout.addWidget(self.line2_combo)
        elif ctype == "两直线垂直":
            self.cons_select_layout.addWidget(QLabel("直线1:"))
            self.line1_combo = QComboBox()
            self.cons_select_layout.addWidget(self.line1_combo)
            self.cons_select_layout.addWidget(QLabel("直线2:"))
            self.line2_combo = QComboBox()
            self.cons_select_layout.addWidget(self.line2_combo)
        elif ctype == "两直线夹角":
            self.cons_select_layout.addWidget(QLabel("直线1:"))
            self.line1_combo = QComboBox()
            self.cons_select_layout.addWidget(self.line1_combo)
            self.cons_select_layout.addWidget(QLabel("直线2:"))
            self.line2_combo = QComboBox()
            self.cons_select_layout.addWidget(self.line2_combo)
            self.cons_select_layout.addWidget(QLabel("夹角(弧度):"))
            self.angle_edit = QLineEdit()
            self.cons_select_layout.addWidget(self.angle_edit)

        # 更新所有 ComboBox 选项（从已定义对象列表）
        self._refresh_object_combos()

    def _refresh_object_combos(self):
        names = list(self.solver.objects.keys())
        for child in self.findChildren(QComboBox):
            if child is not self.type_combo and child is not self.cons_combo:
                child.clear()
                child.addItems(names)

    def add_object(self):
        obj_type = self.type_combo.currentText()
        name = self.name_edit.text().strip()
        equation = self.eq_edit.text().strip()

        if not name:
            QMessageBox.warning(self, "输入错误", "请输入名称")
            return
        if obj_type == "点" and not equation:
            QMessageBox.warning(self, "输入错误", "请输入点的坐标")
            return
        if obj_type == "圆锥曲线" and not equation:
            QMessageBox.warning(self, "输入错误", "请输入曲线方程")
            return
        if name in self.solver.objects:
            QMessageBox.warning(self, "重复名称", f"对象 '{name}' 已存在")
            return

        try:
            if obj_type == "点":
                # 解析坐标：支持 "(1,2)" 或 "1,2"
                eq = equation.replace('(', '').replace(')', '')
                parts = eq.split(',')
                if len(parts) == 2:
                    x_val = sp.sympify(parts[0].strip())
                    y_val = sp.sympify(parts[1].strip())
                else:
                    raise ValueError("点坐标格式错误，需要 'x,y'")
                obj = Point(name, x_val, y_val)
            elif obj_type == "直线":
                if equation.strip():  # 如果给出了方程
                    obj = parse_equation(equation, 'line', name)
                else:
                    # 留空：自动创建参数化直线 y = kx + b
                    obj = Line(name)
            elif obj_type == "圆锥曲线":
                obj = parse_equation(equation, 'conic', name)
            else:
                raise ValueError("未知类型")

            self.solver.add_object(obj)
            self.obj_list.addItem(f"{obj_type}: {name} = {equation}")
            self._refresh_object_combos()
            QMessageBox.information(self, "成功", f"已添加 {obj_type} '{name}'")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"无法添加对象:\n{str(e)}")

    def add_constraint(self):
        ctype = self.cons_combo.currentText()
        try:
            if ctype == "点在曲线上":
                point_name = self.point_combo.currentText()
                curve_name = self.curve_combo.currentText()
                if not point_name or not curve_name:
                    raise ValueError("请选择点和曲线")
                point = self.solver.objects[point_name]
                curve = self.solver.objects[curve_name]
                cons = PointOnCurve(point, curve)

            elif ctype == "直线与曲线相切":
                line_name = self.line_combo.currentText()
                curve_name = self.curve_combo.currentText()
                line = self.solver.objects[line_name]
                curve = self.solver.objects[curve_name]
                cons = TangentLine(line, curve)

            elif ctype == "两点距离":
                p1_name = self.point1_combo.currentText()
                p2_name = self.point2_combo.currentText()
                d_str = self.dist_edit.text().strip()
                if not p1_name or not p2_name or not d_str:
                    raise ValueError("请填写完整")
                d = sp.sympify(d_str)
                cons = DistanceConstraint(self.solver.objects[p1_name], self.solver.objects[p2_name], d)

            elif ctype == "两直线平行":
                l1_name = self.line1_combo.currentText()
                l2_name = self.line2_combo.currentText()
                if not l1_name or not l2_name:
                    raise ValueError("请选择两条直线")
                cons = ParallelLines(self.solver.objects[l1_name], self.solver.objects[l2_name])

            elif ctype == "两直线垂直":
                l1_name = self.line1_combo.currentText()
                l2_name = self.line2_combo.currentText()
                if not l1_name or not l2_name:
                    raise ValueError("请选择两条直线")
                cons = PerpendicularLines(self.solver.objects[l1_name], self.solver.objects[l2_name])

            elif ctype == "两直线夹角":
                l1_name = self.line1_combo.currentText()
                l2_name = self.line2_combo.currentText()
                angle_str = self.angle_edit.text().strip()
                if not l1_name or not l2_name or not angle_str:
                    raise ValueError("请选择两条直线并输入夹角")
                angle = sp.sympify(angle_str)
                cons = AngleConstraint(self.solver.objects[l1_name], self.solver.objects[l2_name], angle)

            else:
                raise ValueError("未知约束类型")

            self.solver.add_constraint(cons)
            self._refresh_constraint_list()
            QMessageBox.information(self, "成功", f"已添加约束: {cons}")

        except Exception as e:
            QMessageBox.critical(self, "错误", f"添加约束失败:\n{str(e)}")

    def _refresh_constraint_list(self):
        self.constraint_list.clear()
        for cons in self.solver.constraints:
            self.constraint_list.addItem(str(cons))

    def delete_constraint(self):
        current_row = self.constraint_list.currentRow()
        if current_row < 0:
            return
        del self.solver.constraints[current_row]
        self._refresh_constraint_list()

    def delete_object(self):
        current_row = self.obj_list.currentRow()
        if current_row < 0:
            return
        item_text = self.obj_list.currentItem().text()
        # 从 "圆锥曲线: E = x^2/4 + y^2/9 - 1" 提取名称
        name = item_text.split(":")[1].split("=")[0].strip()
        if name in self.solver.objects:
            del self.solver.objects[name]
            # 同时删除涉及该对象的约束
            self.solver.constraints = [c for c in self.solver.constraints if not any(getattr(obj, 'name', None) == name for obj in c.objects)]
            self.obj_list.takeItem(current_row)
            self._refresh_object_combos()
            self._refresh_constraint_list()