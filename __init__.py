"""DSL2Py - DSL to Python Workflow Engine

一个轻量级的工作流引擎，将 YAML DSL 转换为可执行的 Python 代码
"""

# 先导入节点以触发注册
import backend.nodes  # noqa: F401

from .main import DSL2Py, WorkflowRunner
from backend.core import (
    WorkflowContext,
    NodeRegistry,
    DSLParser,
    WorkflowGraph,
    WorkflowEngine
)
from backend.utils import LLMClient

__version__ = '0.1.0'

__all__ = [
    'DSL2Py',
    'WorkflowRunner',
    'WorkflowContext',
    'NodeRegistry',
    'DSLParser',
    'WorkflowGraph',
    'WorkflowEngine',
    'LLMClient',
]
