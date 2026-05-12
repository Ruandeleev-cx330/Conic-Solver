from PyQt6.QtCore import QThread, pyqtSignal
from .solver import GeometrySolver
from .step_generator import StepRecorder

class SolverThread(QThread):
    """求解线程，支持进度和取消"""
    progress = pyqtSignal(str)
    finished = pyqtSignal(object, object)  # solutions, recorder
    error = pyqtSignal(str)

    def __init__(self, solver: GeometrySolver):
        super().__init__()
        self.solver = solver
        self._is_cancelled = False
        self.recorder = StepRecorder()

    def cancel(self):
        self._is_cancelled = True
        self.progress.emit("求解已取消")

    def run(self):
        try:
            # 自定义 progress_callback，检查取消标志
            def cb(msg):
                if self._is_cancelled:
                    raise InterruptedError("用户取消")
                self.progress.emit(msg)

            solutions = self.solver.solve(progress_callback=cb, step_recorder=self.recorder)
            if not self._is_cancelled:
                self.finished.emit(solutions, self.recorder)
        except InterruptedError:
            self.error.emit("求解被取消")
        except Exception as e:
            self.error.emit(f"求解错误: {str(e)}")