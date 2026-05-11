import sympy as sp
from itertools import product
from .step_generator import StepRecorder
from .geometry import Point, Line, Conic   # 新增此行

class GeometrySolver:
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

    def solve(self, step_recorder: StepRecorder = None):
        if step_recorder:
            step_recorder.clear()
            # 阶段1：设未知数
            step_recorder.start_phase("引入未知数")
            self.auto_add_unknowns(step_recorder)  # 会在内部添加设参步骤

        eqs = self.build_equations()
        unknowns = [s for s in self.symbols if isinstance(s, sp.Symbol)]

        if step_recorder:
            # 阶段2：列出所有约束方程
            step_recorder.start_phase("根据几何条件列方程")
            step_recorder.add_step("得到以下方程组：", [sp.Eq(e, 0) if isinstance(e, sp.Expr) else e for e in eqs])

        if not unknowns:
            self.solutions = []
            return []

        # 阶段3：求解
        if step_recorder:
            step_recorder.start_phase("联立求解方程组")
        solutions = sp.solve(eqs, unknowns, dict=True)
        self.solutions = solutions

        if step_recorder:
            if len(solutions) == 0:
                step_recorder.add_step("方程组无解。", result=[])
            else:
                step_recorder.add_step(f"解得 {len(solutions)} 组解：", result=solutions)

        return solutions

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