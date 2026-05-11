import sympy as sp
from core.geometry import Point, Line, Conic
from core.parser import parse_equation
from core.constraints import PointOnCurve, TangentLine
from core.solver import GeometrySolver
from core.step_generator import StepRecorder


def main():
    print("===== 解析几何求解器演示（CLI）=====")
    # 示例：椭圆 x^2/4 + y^2/9 = 1，求过焦点 (sqrt(5), 0) 的切线
    # 1. 定义曲线
    ellipse = Conic("E", "x**2/4 + y**2/9 - 1")
    # 2. 定义焦点（已知点，坐标具体值）
    F = Point("F", sp.sqrt(5), 0)
    # 3. 定义直线（未知斜率 k）
    L = Line("L")  # 会自动创建方程 y = L_k*x + L_b

    # 4. 约束：直线过焦点
    c1 = PointOnCurve(F, L)  # 直线过点 F
    c2 = TangentLine(L, ellipse)  # 直线与椭圆相切（无指定切点，用判别式法）

    solver = GeometrySolver()
    solver.add_object(ellipse)
    solver.add_object(F)
    solver.add_object(L)
    solver.add_constraint(c1)
    solver.add_constraint(c2)

    recorder = StepRecorder()
    solutions = solver.solve(recorder)

    # 打印步骤
    for i, step in enumerate(recorder.get_steps(), 1):
        print(f"\n**步骤 {i}**: {step['description']}")
        if step['equations']:
            for eq in step['equations']:
                print(f"    {sp.latex(eq)}")
        if step['result']:
            print(f"  结果: {sp.latex(step['result'])}")

    # 显示所有解
    print("\n===== 所有切线方程 =====")
    for i, sol in enumerate(solutions):
        # 将解代入直线方程得到具体表达式
        k_val = sol[L.k]
        b_val = sol[L.b]
        tangent_eq = sp.Eq(sp.symbols('y'), k_val * sp.symbols('x') + b_val)
        print(f"解 {i + 1}: {sp.latex(tangent_eq)}")


if __name__ == "__main__":
    main()