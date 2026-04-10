"""DSL2Py 主入口

提供便捷的 API 用于加载和执行工作流
"""

import os
import logging
import configparser
from pathlib import Path
from typing import Dict, Any, Optional
from backend.core.parser import DSLParser
from backend.core.unified_parser import UnifiedParser
from backend.core.parser_canonical import CanonicalParser
from backend.core.adapters import AliBailianAdapter
from backend.core.workflow import WorkflowGraph
from backend.core.engine import WorkflowEngine
from backend.utils.llm_client import LLMClient
from backend.utils.log_config import setup_all_logs

# 配置日志（使用轮转日志，所有日志文件限制为 200MB）
setup_all_logs(max_mb=200, backup_count=5)

logger = logging.getLogger(__name__)


class DSL2Py:
    """DSL2Py 主类

    提供工作流加载和执行的一键式 API
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        default_model: Optional[str] = None,
        config_file: str = "config.ini"
    ):
        """初始化 DSL2Py

        Args:
            api_key: LLM API 密钥，如果为 None 则从配置文件或环境变量读取
            base_url: LLM API 基础 URL，如果为 None 则从配置文件或环境变量读取
            default_model: 默认模型名称，如果为 None 则从配置文件读取
            config_file: 配置文件路径，相对于项目根目录
        """
        # 读取配置文件
        config = self._load_config(config_file)

        # 优先级：参数 > 环境变量 > 配置文件 > 默认值
        self.api_key = (
            api_key or
            os.getenv('DASHSCOPE_API_KEY') or
            config.get('api_key')
        )
        self.base_url = (
            base_url or
            os.getenv('DASHSCOPE_BASE_URL') or
            config.get('base_url') or
            'https://dashscope.aliyuncs.com/compatible-mode/v1'
        )
        self.default_model = (
            default_model or
            config.get('model') or
            'qwen-max'
        )

        # 初始化 LLM 客户端
        if self.api_key:
            self.llm_client = LLMClient(
                api_key=self.api_key,
                base_url=self.base_url,
                default_model=self.default_model
            )
            logger.info("LLM client initialized")
        else:
            self.llm_client = None
            logger.warning("LLM client not initialized (no API key provided)")

    @staticmethod
    def _load_config(config_file: str) -> Dict[str, str]:
        """从配置文件读取配置

        Args:
            config_file: 配置文件路径

        Returns:
            配置字典
        """
        config_dict = {}

        # 获取项目根目录
        project_root = Path(__file__).resolve().parent.parent
        config_path = project_root / config_file

        if config_path.exists():
            try:
                config = configparser.ConfigParser()
                config.read(config_path, encoding='utf-8')

                # 读取 dashscope 配置节
                if 'dashscope' in config:
                    section = config['dashscope']
                    config_dict['api_key'] = section.get('api_key', '').strip()
                    config_dict['base_url'] = section.get('base_url', '').strip()
                    config_dict['model'] = section.get('model', '').strip()

                logger.info(f"Loaded config from: {config_path}")
            except Exception as e:
                logger.warning(f"Failed to load config file: {e}")
        else:
            logger.debug(f"Config file not found: {config_path}")

        return config_dict

    @classmethod
    def from_yaml(
        cls,
        yaml_path: str,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None
    ) -> 'WorkflowRunner':
        """从 YAML 文件加载工作流

        Args:
            yaml_path: YAML 文件路径
            api_key: LLM API 密钥
            base_url: LLM API 基础 URL

        Returns:
            WorkflowRunner 实例
        """
        # 如果没有提供参数，使用默认配置
        kwargs = {}
        if api_key is not None:
            kwargs['api_key'] = api_key
        if base_url is not None:
            kwargs['base_url'] = base_url

        dsl2py = cls(**kwargs)

        # 加载并解析 DSL (支持 Canonical 和 Ali Bailian 格式)
        dsl_dict = UnifiedParser.load(yaml_path)

        # 构建工作流图
        graph = WorkflowGraph(dsl_dict)

        # 创建执行引擎
        engine = WorkflowEngine(graph, llm_client=dsl2py.llm_client)

        return WorkflowRunner(engine)

    @classmethod
    def from_dsl(
        cls,
        dsl_dict: Dict[str, Any],
        api_key: Optional[str] = None,
        base_url: Optional[str] = None
    ) -> 'WorkflowRunner':
        """从 DSL 字典加载工作流"""
        kwargs = {}
        if api_key is not None:
            kwargs['api_key'] = api_key
        if base_url is not None:
            kwargs['base_url'] = base_url

        dsl2py = cls(**kwargs)

        detected = CanonicalParser.detect_format(dsl_dict)
        if detected == "canonical":
            canonical = dsl_dict
            CanonicalParser.validate(canonical)
        else:
            canonical = AliBailianAdapter.adapt(dsl_dict)
            CanonicalParser.validate(canonical)

        graph = WorkflowGraph(canonical)
        engine = WorkflowEngine(graph, llm_client=dsl2py.llm_client)
        return WorkflowRunner(engine)

    @classmethod
    def quick_run(
        cls,
        yaml_path: str,
        inputs: Dict[str, Any],
        api_key: Optional[str] = None,
        base_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """一键执行：加载 + 运行

        Args:
            yaml_path: YAML 文件路径
            inputs: 输入数据
            api_key: LLM API 密钥
            base_url: LLM API 基础 URL

        Returns:
            执行结果
        """
        runner = cls.from_yaml(yaml_path, api_key=api_key, base_url=base_url)
        return runner.run(inputs)


class WorkflowRunner:
    """工作流运行器

    封装工作流执行引擎，提供便捷的执行接口
    """

    def __init__(self, engine: WorkflowEngine):
        """初始化运行器

        Args:
            engine: 工作流执行引擎
        """
        self.engine = engine

    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """执行工作流

        Args:
            inputs: 输入数据

        Returns:
            执行结果
        """
        logger.info(f"Running workflow with inputs: {list(inputs.keys())}")
        result = self.engine.run(inputs)
        logger.info("Workflow completed")
        return result

    def reset(self) -> None:
        """重置工作流（清空上下文）"""
        self.engine.reset()

    def get_context(self):
        """获取当前上下文"""
        return self.engine.get_context()


# 使用示例
if __name__ == '__main__':
    import sys

    # 示例 1: 快速执行
    if len(sys.argv) > 1:
        yaml_file = sys.argv[1]

        # 示例输入数据
        sample_inputs = {
            'answer': '光合作用',
            'count': 1,
            'imageurl': 'https://example.com/image.jpg',
            'subject': '生物',
            'question': '植物通过[空格]产生氧气'
        }

        try:
            result = DSL2Py.quick_run(yaml_file, sample_inputs)
            print("\n" + "=" * 60)
            print("工作流执行结果:")
            print("=" * 60)
            print(result)
        except Exception as e:
            logger.error(f"执行失败: {e}", exc_info=True)
            sys.exit(1)

    else:
        print("用法: python main.py <yaml_file>")
        print("\n示例:")
        print("  python main.py template.yml")
