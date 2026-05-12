class BranchNode:
    """推导树的节点"""
    def __init__(self, description, solution_snapshot=None):
        self.description = description
        self.solution = solution_snapshot  # 该节点对应的解快照
        self.children = []                 # 子分支列表

    def add_child(self, node):
        self.children.append(node)

class BranchManager:
    def __init__(self):
        self.root = BranchNode("初始问题")
        self.current_node = self.root

    def switch_to(self, node):
        self.current_node = node

    # 更多操作将在后续阶段实现