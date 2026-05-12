import sympy as sp
from abc import ABC, abstractmethod

class GeometricObject(ABC):
    """所有几何对象的基类"""
    @abstractmethod
    def to_sympy_expr(self):
        """返回该对象的符号表达式，用于方程构建"""
        pass

# ---------- 点 ----------
class Point(GeometricObject):
    def __init__(self, name: str, x=None, y=None):
        self.name = name
        self.x = x if x is not None else sp.symbols(f'{name}_x')
        self.y = y if y is not None else sp.symbols(f'{name}_y')

    def to_sympy_expr(self):
        # 点本身不需要方程，仅提供坐标
        return None

    def distance_to(self, other: 'Point'):
        return sp.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)

    def __repr__(self):
        return f"Point({self.name}, ({self.x}, {self.y}))"

# ---------- 直线 ----------
class Line(GeometricObject):
    def __init__(self, name: str, expr=None, params: dict = None):
        """
        表达式形式：y = k*x + b 或 A*x + B*y + C = 0
        若不提供，则自动创建符号参数
        """
        self.name = name
        if expr is not None:
            self.expr = sp.sympify(expr)
            # 解析成方程形式 expr = 0
            self.equation = sp.Eq(self.expr, 0) if not isinstance(expr, sp.Eq) else expr
        else:
            # 缺省：y = k*x + b
            self.k = sp.symbols(f'{self.name}_k')
            self.b = sp.symbols(f'{self.name}_b')
            x, y = sp.symbols('x y')
            self.equation = sp.Eq(y, self.k * x + self.b)
            self.expr = y - self.k*x - self.b

    def to_sympy_expr(self):
        return self.equation

    def substitute_point(self, point: Point):
        """返回点在直线上的方程"""
        eq = self.equation
        x, y = sp.symbols('x y')
        sub_eq = eq.subs({x: point.x, y: point.y})
        return sp.simplify(sub_eq.lhs - sub_eq.rhs)  # 转为 = 0 的形式

    def get_explicit_form(self, x_sym, y_sym):
        """尝试解出 y = ... 或 x = ...，返回 (expr, independent_var)"""
        eq = self.equation
        try:
            y_expr = sp.solve(eq, y_sym)[0]
            return y_expr, x_sym
        except:
            x_expr = sp.solve(eq, x_sym)[0]
            return x_expr, y_sym

    def slope_as_symbol(self):
        """如果直线是 y=kx+b 形式，返回斜率符号"""
        if hasattr(self, 'k'):
            return self.k
        # 从一般式提取斜率符号（简化处理）
        A, B, C = sp.symbols(f'{self.name}_A {self.name}_B {self.name}_C')
        return -A/B  # 需要更严谨的处理，当前略

# ---------- 圆锥曲线 ----------
class Conic(GeometricObject):
    def __init__(self, name: str, expr):
        """
        expr 为字符串或 sympy 表达式，形如
        "x^2/a^2 + y^2/b^2 - 1"（默认=0）
        """
        self.name = name
        self.expr = sp.sympify(expr)
        self.equation = sp.Eq(self.expr, 0)

    def to_sympy_expr(self):
        return self.equation

    def substitute_point(self, point: Point):
        """点在曲线上的方程"""
        eq = self.equation
        x, y = sp.symbols('x y')
        sub_eq = eq.subs({x: point.x, y: point.y})
        return sp.simplify(sub_eq.lhs - sub_eq.rhs)

    def tangent_line_through_point(self, point: Point):
        """
        返回过曲线上一点的切线方程（隐式微分法）
        实际使用需结合求解器，此处仅返回条件表达式
        """
        x, y = sp.symbols('x y')
        F = self.expr
        # 偏导数
        Fx = sp.diff(F, x)
        Fy = sp.diff(F, y)
        # 切线方程：Fx(P)*(x-P.x) + Fy(P)*(y-P.y) = 0
        sub_Fx = Fx.subs({x: point.x, y: point.y})
        sub_Fy = Fy.subs({x: point.x, y: point.y})
        tangent_expr = sub_Fx*(x - point.x) + sub_Fy*(y - point.y)
        return sp.Eq(tangent_expr, 0)