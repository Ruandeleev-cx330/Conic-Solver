import sympy as sp
from .geometry import Point, Line

# ---------- 预定义目标表达式生成 ----------
def distance_expr(p1: Point, p2: Point) -> sp.Expr:
    """返回点 p1 与 p2 距离的符号表达式"""
    return sp.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)

def slope_expr(line: Line, x_sym=None, y_sym=None) -> sp.Expr:
    """返回直线斜率的符号表达式（垂直线返回无穷大符号）"""
    if x_sym is None:
        x_sym, y_sym = sp.symbols('x y')
    # 尝试从直线方程解出 y = kx + b
    eq = line.equation
    # 解 y
    try:
        y_expr = sp.solve(eq, y_sym)[0]
        return sp.diff(y_expr, x_sym)
    except (IndexError, NotImplementedError):
        # 可能为垂直线 x = c，斜率为无穷
        return sp.oo

def angle_between_expr(l1: Line, l2: Line) -> sp.Expr:
    """返回两直线夹角的符号表达式（锐角，弧度）"""
    x_sym, y_sym = sp.symbols('x y')
    k1 = slope_expr(l1, x_sym, y_sym)
    k2 = slope_expr(l2, x_sym, y_sym)
    # 处理无穷斜率
    if k1 == sp.oo and k2 == sp.oo:
        return sp.Integer(0)   # 平行垂直线夹角0
    if k1 == sp.oo:
        # l1 垂直，夹角 = |pi/2 - arctan(k2)|
        return sp.Abs(sp.pi/2 - sp.atan(k2))
    if k2 == sp.oo:
        return sp.Abs(sp.pi/2 - sp.atan(k1))
    # 一般情况 tanθ = |(k1 - k2)/(1 + k1*k2)|
    tan_theta = sp.Abs((k1 - k2) / (1 + k1*k2))
    return sp.atan(tan_theta)

def point_to_line_distance_expr(p: Point, line: Line) -> sp.Expr:
    """点到直线距离的符号表达式（一般式推导）"""
    # 直线一般式： A*x + B*y + C = 0
    x_sym, y_sym = sp.symbols('x y')
    # 将 line.equation 转为 A*x+B*y+C 形式
    eq = line.equation
    # 将等式转换为左边减右边 = 0
    if isinstance(eq, sp.Eq):
        expr = sp.simplify(eq.lhs - eq.rhs)
    else:
        expr = sp.simplify(eq)   # 假定已经是表达式=0
    # 提取系数 A, B, C
    # 对于多项式，系数通过 sp.Poly(expr, x_sym, y_sym) 获取
    poly = sp.Poly(expr, x_sym, y_sym)
    coeffs = poly.coeffs()
    if poly.total_degree() == 1:
        # 确保形式 A*x + B*y + C
        A = poly.coeff_monomial(x_sym)
        B = poly.coeff_monomial(y_sym)
        C = poly.coeff_monomial(1)
        return sp.Abs(A*p.x + B*p.y + C) / sp.sqrt(A**2 + B**2)
    else:
        # 退化情况
        raise ValueError("直线方程不是一次方程")

def point_on_curve_check_expr(p: Point, curve) -> sp.Expr:
    """返回点代入曲线方程的值（应为0）"""
    return curve.substitute_point(p)
