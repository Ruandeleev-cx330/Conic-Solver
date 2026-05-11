import numpy as np
import sympy as sp
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from core.geometry import Point, Line, Conic

class PlotCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure(figsize=(5, 4), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_aspect('equal')
        self.ax.grid(True, linestyle='--', alpha=0.7)
        self.ax.axhline(y=0, color='k', linewidth=0.8)
        self.ax.axvline(x=0, color='k', linewidth=0.8)

        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)

        self.default_xlim = (-8, 8)
        self.default_ylim = (-8, 8)
        self.ax.set_xlim(self.default_xlim)
        self.ax.set_ylim(self.default_ylim)

    def clear_plot(self):
        self.ax.cla()
        self.ax.set_aspect('equal')
        self.ax.grid(True, linestyle='--', alpha=0.7)
        self.ax.axhline(y=0, color='k', linewidth=0.8)
        self.ax.axvline(x=0, color='k', linewidth=0.8)
        self.ax.set_xlim(self.default_xlim)
        self.ax.set_ylim(self.default_ylim)

    def plot_objects(self, objects: dict, solution: dict):
        """
        objects: name -> GeometricObject
        solution: 符号替换字典（sympy 解）
        """
        self.clear_plot()
        x_sym, y_sym = sp.symbols('x y')

        for name, obj in objects.items():
            if isinstance(obj, Point):
                # 辅助函数：安全转换为浮点数
                def to_float(val, default=0.0):
                    """稳健的 sympy 表达式转 float，失败时返回 default"""
                    try:
                        # 若已经是 Python 数值
                        return float(val)
                    except (TypeError, ValueError):
                        pass
                    if hasattr(val, 'free_symbols') and val.free_symbols:
                        # 仍有未替换的符号，无法求值 → 返回默认值
                        print(f"Warning: can't evaluate {val}, using {default}")
                        return default
                    try:
                        # 使用 evalf 求数值近似
                        num = val.evalf()
                        return float(num)
                    except Exception as e:
                        print(f"Warning: {e} for {val}, using {default}")
                        return default

                px = to_float(obj.x.subs(solution)) if obj.x in solution else to_float(obj.x)
                py = to_float(obj.y.subs(solution)) if obj.y in solution else to_float(obj.y)

            elif isinstance(obj, Line):
                eq = obj.equation.subs(solution)
                # 检查是否还有自由符号（除了 x, y）
                free_syms = eq.free_symbols - {x_sym, y_sym}
                if free_syms:
                    # 仍有未解出的符号，无法绘图，跳过
                    print(f"Warning: Line {name} has unresolved symbols: {free_syms}")
                    continue

                try:
                    y_expr = sp.solve(eq, y_sym)[0]
                    # 再次检查 y_expr 的自由符号
                    if y_expr.free_symbols - {x_sym}:
                        print(f"Warning: Line {name} y_expr has unresolved symbols: {y_expr.free_symbols}")
                        continue
                    f = sp.lambdify(x_sym, y_expr, 'numpy')
                    x_vals = np.linspace(self.ax.get_xlim()[0], self.ax.get_xlim()[1], 200)
                    y_vals = np.array([float(f(x)) for x in x_vals])  # 逐个确保数值
                    self.ax.plot(x_vals, y_vals, label=name)
                except:
                    # 无法解出 y，尝试解出 x（垂直线）
                    try:
                        x_expr = sp.solve(eq, x_sym)[0]
                        if x_expr.free_symbols:
                            print(f"Warning: Line {name} x_expr has unresolved symbols")
                            continue
                        x_val = float(sp.N(x_expr))
                        y_vals = np.linspace(self.ax.get_ylim()[0], self.ax.get_ylim()[1], 50)
                        self.ax.plot([x_val]*50, y_vals, label=name)
                    except Exception as e:
                        print(f"Warning: Cannot plot line {name}: {e}")

            elif isinstance(obj, Conic):
                expr = obj.expr.subs(solution)
                free_syms = expr.free_symbols - {x_sym, y_sym}
                if free_syms:
                    print(f"Warning: Conic {name} has unresolved symbols: {free_syms}")
                    continue
                f = sp.lambdify((x_sym, y_sym), expr, 'numpy')
                xs = np.linspace(self.ax.get_xlim()[0], self.ax.get_xlim()[1], 400)
                ys = np.linspace(self.ax.get_ylim()[0], self.ax.get_ylim()[1], 400)
                X, Y = np.meshgrid(xs, ys)
                Z = f(X, Y)
                self.ax.contour(X, Y, Z, levels=[0], colors='blue', linewidths=1.5)

        self.ax.legend()
        self.canvas.draw()