import sympy as sp
from itertools import product
from .step_generator import StepRecorder
from .geometry import Point, Line, Conic   # 新增此行

class GeometrySolver:
    @staticmethod
    def _partition_equations(eqs, unknowns):
        """将方程组分为线性方程和非线性方程"""
        linear_eqs = []
        nonlinear_eqs = []
        for eq in eqs:
            # 判断是否为线性：检查关于 unknowns 的最高总次数 ≤1
            # 先将等式转为表达式 = 0
            if isinstance(eq, sp.Eq):
                expr = sp.simplify(eq.lhs - eq.rhs)
            else:
                expr = sp.simplify(eq)
            # 使用 Poly 判断
            try:
                poly = sp.Poly(expr, *unknowns)
                if poly.total_degree() <= 1:
                    linear_eqs.append(sp.Eq(expr, 0))
                else:
                    nonlinear_eqs.append(sp.Eq(expr, 0))
            except sp.PolynomialError:
                nonlinear_eqs.append(sp.Eq(expr, 0))
        return linear_eqs, nonlinear_eqs

    def __init__(self):
        self.objects = {}          # name -> GeometricObject
        self.constraints = []      # list of Constraint
        self.symbols = set()       # 所有未知符号
        self.equations = []        # 符号方程列表
        self.solutions = []        # 解列表（字典）
        self.branch_root = None    # 预留分支树节点

    def add_object(self, obj):
        self.objects[obj.name] = obj
        self._update_symbols()

    def add_constraint(self, constraint):
        self.constraints.append(constraint)
        # 矛盾检测：尝试求解当前所有方程，若无解则移除并报错
        if self._check_contradiction():
            self.constraints.pop()
            raise ValueError(f"添加约束 {constraint.ctype} 导致矛盾，无法满足")

    def _check_contradiction(self):
        """检测当前约束集是否有解（忽略已赋值的符号，只考虑纯未知数）"""
        eqs = self.build_equations()
        if not eqs:
            return False
        unknowns = list(self.symbols)
        unknowns = [s for s in unknowns if isinstance(s, sp.Symbol)]
        if not unknowns:
            return False
        try:
            sol = sp.solve(eqs, unknowns, dict=True)
            return len(sol) == 0  # 无解 → 矛盾
        except Exception:
            # 求解过程出错，保守视为矛盾
            return True

    def add_constraint(self, constraint):
        self.constraints.append(constraint)

    def _update_symbols(self):
        """收集当前所有对象中的符号变量"""
        self.symbols = set()
        for obj in self.objects.values():
            if isinstance(obj, Point):
                self.symbols.update([obj.x, obj.y])
            elif isinstance(obj, Line):
                # 提取直线方程中的自由符号
                # 简化：扫描方程中所有自由符号
                eq = obj.equation
                self.symbols.update(eq.free_symbols)
            elif isinstance(obj, Conic):
                eq = obj.equation
                self.symbols.update(eq.free_symbols)

    def build_equations(self):
        """收集所有约束方程，同时记录步骤"""
        self.equations = []
        for c in self.constraints:
            eqs = c.to_equations()
            self.equations.extend(eqs)
        return self.equations

    def auto_add_unknowns(self, step_recorder):
        """
        遍历约束，自动补全必要的未知数（如斜率、切点）
        并生成说明步骤。
        """
        from .constraints import TangentLine, PointOnCurve
        # 检查是否有未指定斜率的直线（缺省直线已有参数，无需再设）
        # 但我们需要检查是否需要引入切点变量
        for cons in self.constraints:
            if isinstance(cons, TangentLine) and cons.at_point is None:
                # 无指定切点，需要创建切点符号
                # 为避免重复创建，检查是否已存在以切点命名的点
                # 约定使用 T_切线名_曲线名 命名
                t_name = f"T_{cons.line.name}_{cons.curve.name}"
                if t_name not in self.objects:
                    x_t, y_t = sp.symbols(f'{t_name}_x {t_name}_y')
                    tangent_point = Point(t_name, x_t, y_t)
                    self.add_object(tangent_point)
                    # 添加切点在曲线上、直线过切点等约束
                    self.add_constraint(PointOnCurve(tangent_point, cons.curve))
                    # 注意：避免递归调用 add_constraint，这里直接 append 并跳过检测？
                    # 矛盾检测可暂缓，我们直接构造方程时处理即可。
                    # 简单做法：直接追加到列表，不触发检测
                    self.constraints.append(PointOnCurve(tangent_point, cons.curve))
                    step_recorder.add_step(
                        f"为切线条件自动设切点 {t_name}({x_t}, {y_t})",
                        [sp.Eq(cons.curve.expr.subs({sp.symbols('x'): x_t, sp.symbols('y'): y_t}), 0)]
                    )
                # 更新约束中的 at_point 引用
                cons.at_point = self.objects[t_name]
                # 同时需要添加直线过切点的约束（已在 TangentLine 的 to_equations 中处理）
        # 后续可扩展：若直线仅有“过点”约束，自动设参数（已在 Line 缺省构造中实现）

    def solve(self, step_recorder=None, progress_callback=None):
        """
        符号求解（分步优化）
        progress_callback: 可调用对象，接收字符串描述当前进度
        """
        if step_recorder:
            step_recorder.clear()
            step_recorder.start_phase("引入未知数")
            self.auto_add_unknowns(step_recorder)

        if progress_callback:
            progress_callback("构建约束方程组...")
        eqs = self.build_equations()
        unknowns = [s for s in self.symbols if isinstance(s, sp.Symbol)]

        if not unknowns:
            self.solutions = []
            return []

        # 将方程转为等式形式
        eqs = [sp.Eq(sp.simplify(e.lhs - e.rhs) if isinstance(e, sp.Eq) else sp.simplify(e), 0) for e in eqs]

        if progress_callback:
            progress_callback("分离线性与非线性方程...")
        linear_eqs, nonlinear_eqs = self._partition_equations(eqs, unknowns)

        # 先解线性部分
        sub_solutions = {}
        if linear_eqs:
            if progress_callback:
                progress_callback(f"求解线性方程组 ({len(linear_eqs)} 个方程)...")
            # 从线性方程中解出部分变量
            try:
                sol_linear = sp.solve(linear_eqs, unknowns, dict=True, manual=True, simplify=False)
            except Exception:
                sol_linear = sp.solve(linear_eqs, unknowns, dict=True)
            if sol_linear:
                # 取第一组解（线性方程应有唯一解或无穷多解，此处取第一组用于消元）
                sub_solutions = sol_linear[0]
                # 代入非线性方程及剩余未知数
                new_nonlinear = []
                for eq in nonlinear_eqs:
                    new_eq = eq.subs(sub_solutions)
                    new_nonlinear.append(sp.simplify(new_eq))
                # 剩余未知数
                remaining_unknowns = [u for u in unknowns if u not in sub_solutions]
                unknowns = remaining_unknowns
                nonlinear_eqs = new_nonlinear

        if progress_callback:
            progress_callback(f"求解非线性方程组 ({len(nonlinear_eqs)} 个方程, {len(unknowns)} 个未知数)...")

        # 求解剩余方程
        if nonlinear_eqs:
            # 尝试 Groebner 基预处理（可选）
            # 直接求解
            try:
                rest_solutions = sp.solve(nonlinear_eqs, unknowns, dict=True)
            except Exception:
                # 如果失败，回退到最原始的所有方程一起解
                rest_solutions = sp.solve(eqs, unknowns, dict=True)
        else:
            rest_solutions = [{}]  # 无剩余方程，解为线性部分的唯一解

        # 合并解
        final_solutions = []
        for rs in rest_solutions:
            merged = {**sub_solutions, **rs}
            # 对合并解进行简化
            merged_simplified = {k: sp.simplify(v) for k, v in merged.items()}
            final_solutions.append(merged_simplified)

        self.solutions = final_solutions

        if progress_callback:
            progress_callback("求解完成")

        # 步骤记录（不变，但根据阶段简化）
        if step_recorder:
            step_recorder.start_phase("方程组与求解")
            step_recorder.add_step("约束方程组：", [sp.Eq(e, 0) for e in eqs])
            step_recorder.add_step(f"解得 {len(final_solutions)} 组解：", final_solutions)

        return final_solutions

    def get_object_value(self, obj_name, solution: dict):
        """给定一组解，计算某个对象的数值形式（用于后续绘图）"""
        obj = self.objects[obj_name]
        # 此处返回替换后的具体参数，由 UI 处理，暂时略
        pass

    def get_solution_snapshot(self, solution: dict) -> dict:
        """
        将一组符号解转换为数值字典（用于绘图）
        """
        snapshot = {}
        for sym, val in solution.items():
            try:
                snapshot[sym] = float(val.evalf()) if hasattr(val, 'evalf') else float(val)
            except:
                snapshot[sym] = val  # 保留符号
        return snapshot