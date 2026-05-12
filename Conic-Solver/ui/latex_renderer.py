import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['mathtext.fontset'] = 'stix'   # 使用 STIX 字体，支持丰富数学符号
# 支持中文显示
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
import sympy as sp
from io import BytesIO
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import QByteArray

def render_steps_to_pixmaps(steps: list) -> list:
    """将步骤列表转换为 QPixmap 列表，每步生成一张图片"""
    images = []
    for step in steps:
        # 1. 处理阶段标题步骤
        if 'phase' in step:
            title = step['phase']
            lines = [title]
        else:
            lines = []
            desc = step.get('description', '')
            if desc:
                lines.append(desc)

            eqs = step.get('equations')
            if eqs is not None:  # 可能为 None
                for eq in eqs:
                    if isinstance(eq, sp.Basic):
                        lines.append(sp.latex(eq))
                    else:
                        lines.append(str(eq))

            res = step.get('result')
            if res is not None:
                if isinstance(res, list):
                    for sol in res:
                        if isinstance(sol, dict):
                            parts = []
                            for var, val in sol.items():
                                parts.append(f"{sp.latex(var)} = {sp.latex(val)}")
                            lines.append(', '.join(parts))
                        else:
                            lines.append(str(sol))
                elif isinstance(res, sp.Basic):
                    lines.append(sp.latex(res))
                else:
                    lines.append(str(res))

        # 防止空行
        if not lines:
            lines = ["(空步骤)"]

        n = len(lines)
        fig_height = max(1.5, n * 0.6)
        fig, ax = plt.subplots(figsize=(8, fig_height), dpi=100)
        ax.axis('off')
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        for i, line in enumerate(lines):
            y = 1.0 - (i + 0.5) / n
            if any(ord(c) > 127 for c in line):
                ax.text(0.5, y, line, transform=ax.transAxes,
                        fontsize=10, ha='center', va='center',
                        fontfamily='sans-serif')
            else:
                try:
                    ax.text(0.5, y, f"${line}$", transform=ax.transAxes,
                            fontsize=10, ha='center', va='center')
                except Exception:
                    ax.text(0.5, y, line, transform=ax.transAxes,
                            fontsize=10, ha='center', va='center',
                            fontfamily='sans-serif')

        buf = BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight', pad_inches=0.1, dpi=100)
        plt.close(fig)
        buf.seek(0)
        pixmap = QPixmap()
        pixmap.loadFromData(QByteArray(buf.read()))
        images.append(pixmap)
    return images