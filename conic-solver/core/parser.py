import sympy as sp
from .geometry import Point, Line, Conic

def parse_equation(equation_str: str, object_type: str, name: str, known_params: dict = None):
    """
    将方程字符串转换为几何对象。
    - equation_str: 如 "x^2/4 + y^2/9 - 1"
    - object_type: 'line' 或 'conic' 或 'point'
    - name: 对象名称，如 'C1', 'L', 'P'
    - known_params: 若有点的已知坐标，可传入 {'x': 2, 'y': 3}
    返回 GeometricObject 实例
    """
    if known_params is None:
        known_params = {}

    if object_type == 'point':
        x_val = known_params.get('x', None)
        y_val = known_params.get('y', None)
        return Point(name, x_val, y_val)

    elif object_type == 'line':
        # 支持 "y = 2*x + 1" 或 "2*x + 3*y - 6"
        expr = sp.sympify(equation_str)
        return Line(name, expr)

    elif object_type == 'conic':
        # 方程默认视为 f(x,y)=0
        return Conic(name, equation_str)

    else:
        raise ValueError(f"Unsupported object type: {object_type}")