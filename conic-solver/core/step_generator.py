class StepRecorder:
    def __init__(self):
        self.steps = []
        self.current_phase = None

    def start_phase(self, title):
        self.current_phase = title
        self.steps.append({'phase': title})

    def add_step(self, description, equations=None, result=None):
        self.steps.append({
            'description': description,
            'equations': equations,
            'result': result
        })

    def clear(self):
        self.steps.clear()
        self.current_phase = None

    def get_steps(self):
        return self.steps