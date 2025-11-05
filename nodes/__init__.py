"""DSL2Py 节点模块

导入所有节点类以触发装饰器注册
"""

from .base import BaseNode
from .start import StartNode
from .end import EndNode
from .llm import LLMNode
from .judge import JudgeNode
from .variable import VariableHandleNode
from .script import ScriptNode

__all__ = [
    'BaseNode',
    'StartNode',
    'EndNode',
    'LLMNode',
    'JudgeNode',
    'VariableHandleNode',
    'ScriptNode',
]

# 自动注册所有节点类型
# 导入即注册，无需额外操作
