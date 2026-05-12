import sympy as sp

class Constraint:
    """几何约束基类"""
    def __init__(self, ctype: str, objects: list, **kwargs):
        self.ctype = ctype
        self.objects = objects
        self.params = kwargs

    def __str__(self):
        return self.ctype  # 默认，子类会覆盖

    def to_equations(self):
        """
        生成约束对应的符号方程列表。
        子类需要实现。
        """
        raise NotImplementedError

# 具体约束子类
class PointOnCurve(Constraint):
    def __init__(self, point, curve):
        super().__init__('point_on_curve', [point, curve])
        self.point = point
        self.curve = curve

    def to_equations(self):
        return [self.curve.substitute_point(self.point)]

    def __str__(self):
        return f"点 {self.point.name} 在曲线 {self.curve.name} 上"

class TangentLine(Constraint):
    def __init__(self, line, curve, at_point=None):
        """
        at_point: 如果指定切点，则使用导数求切线条件；
                  否则，使用判别式法（仅对一般二次曲线有效）。
        """
        super().__init__('tangent', [line, curve], at_point=at_point)
        self.line = line
        self.curve = curve
        self.at_point = at_point

    def to_equations(self):
        if self.at_point:
            # 切点在曲线上，且切线方程由导数给出
            eq1 = self.curve.substitute_point(self.at_point)
            tangent_eq = self.curve.tangent_line_through_point(self.at_point)
            # 直线的方程应与切线方程等价
            # 简化：要求直线也经过该切点，并且方向一致
            # 将切点代入直线方程，以及直线斜率等于切线斜率
            point_on_line = self.line.substitute_point(self.at_point)
            # 斜率匹配：对一般二次曲线，后续可用隐函数微分，此处先给出框架
            x, y = sp.symbols('x y')
            # 求解 k（斜率）相等：line.slope_as_symbol() = -Fx/Fy @ at_point
            Fx = sp.diff(self.curve.expr, x)
            Fy = sp.diff(self.curve.expr, y)
            slope_curve = -Fx.subs({x: self.at_point.x, y: self.at_point.y}) / \
                           Fy.subs({x: self.at_point.x, y: self.at_point.y})
            k_line = sp.solve(self.line.equation, y)[0].coeff(x)  # 仅适用于 y = kx + b 形式
            return [point_on_line, sp.Eq(k_line, slope_curve)]
        else:
            # 无指定切点，采用联立方程判别式法
            # 将直线方程代入曲线，令判别式=0
            x, y = sp.symbols('x y')
            line_expr = sp.solve(self.line.equation, y)[0]  # y = ...
            curve_expr = self.curve.expr.subs(y, line_expr)
            # 化简为关于 x 的多项式
            poly = sp.Poly(sp.simplify(curve_expr), x)
            # 判别式 = 0
            if poly.degree() == 2:
                a, b, c = poly.coeffs()
                discriminant = b**2 - 4*a*c
                return [sp.Eq(discriminant, 0)]
            else:
                # 不是二次方程，可能是退化情况，需要另行处理
                return [sp.Eq(poly.as_expr(), 0)]

    def __str__(self):
        if self.at_point:
            return f"直线 {self.line.name} 与曲线 {self.curve.name} 相切于点 {self.at_point.name}"
        return f"直线 {self.line.name} 与曲线 {self.curve.name} 相切"

class DistanceConstraint(Constraint):
    def __init__(self, point1, point2, distance):
        super().__init__('distance', [point1, point2], distance=distance)
        self.p1 = point1
        self.p2 = point2
        self.d = distance

    def to_equations(self):
        d_sq = (self.p1.x - self.p2.x)**2 + (self.p1.y - self.p2.y)**2
        return [sp.Eq(d_sq, self.d**2)]

    def __str__(self):
        return f"点 {self.p1.name} 与点 {self.p2.name} 的距离 = {self.d}"

class ParallelLines(Constraint):
    """两直线平行"""
    def __init__(self, line1, line2):
        super().__init__('parallel', [line1, line2])
        self.line1 = line1
        self.line2 = line2

    def to_equations(self):
        # 提取斜率：分别从直线方程解出 y，斜率等于 -A/B（一般式）
        # 为通用，使用隐函数求导或直接比较系数
        # 简化：解出 y 的显式，比较斜率
        x, y = sp.symbols('x y')
        y1_expr = sp.solve(self.line1.equation, y)
        y2_expr = sp.solve(self.line2.equation, y)
        if y1_expr and y2_expr:
            slope1 = sp.diff(y1_expr[0], x)
            slope2 = sp.diff(y2_expr[0], x)
            return [sp.Eq(slope1, slope2)]
        else:
            # 垂直线情况：x = c1, x = c2 → 自动平行（斜率无穷）
            x1_expr = sp.solve(self.line1.equation, x)
            x2_expr = sp.solve(self.line2.equation, x)
            if x1_expr and x2_expr:
                # 已经平行，无需额外方程
                return []
            raise ValueError("无法确定直线斜率")

    def __str__(self):
        return f"直线 {self.line1.name} ∥ 直线 {self.line2.name}"

class PerpendicularLines(Constraint):
    """两直线垂直"""
    def __init__(self, line1, line2):
        super().__init__('perpendicular', [line1, line2])
        self.line1 = line1
        self.line2 = line2

    def to_equations(self):
        x, y = sp.symbols('x y')
        y1_expr = sp.solve(self.line1.equation, y)
        y2_expr = sp.solve(self.line2.equation, y)
        if y1_expr and y2_expr:
            slope1 = sp.diff(y1_expr[0], x)
            slope2 = sp.diff(y2_expr[0], x)
            return [sp.Eq(slope1 * slope2, -1)]
        else:
            # 一条为垂直线 x=c1，另一条为水平线 y=... 时垂直
            x1_expr = sp.solve(self.line1.equation, x)
            if x1_expr and y2_expr:
                # x=c1 与 y=... 垂直，无需额外条件（因 y=... 水平，斜率0）
                return []
            x2_expr = sp.solve(self.line2.equation, x)
            if y1_expr and x2_expr:
                return []
            raise ValueError("无法确定垂直关系")

    def __str__(self):
        return f"直线 {self.line1.name} ⟂ 直线 {self.line2.name}"

class AngleConstraint(Constraint):
    """两条直线夹角（弧度）"""
    def __init__(self, line1, line2, angle):
        super().__init__('angle', [line1, line2], angle=angle)
        self.line1 = line1
        self.line2 = line2
        self.angle = angle

    def to_equations(self):
        # tan(θ) = |(k1 - k2)/(1 + k1*k2)|
        x, y = sp.symbols('x y')
        y1_expr = sp.solve(self.line1.equation, y)
        y2_expr = sp.solve(self.line2.equation, y)
        if y1_expr and y2_expr:
            k1 = sp.diff(y1_expr[0], x)
            k2 = sp.diff(y2_expr[0], x)
            tan_diff = sp.Abs((k1 - k2)/(1 + k1*k2))
            return [sp.Eq(tan_diff, sp.tan(self.angle))]
        raise ValueError("暂不支持含垂直线的夹角约束")

    def __str__(self):
        return f"∠(直线 {self.line1.name}, 直线 {self.line2.name}) = {self.angle}"