"""简单测试脚本

测试工作流引擎的基本功能
"""

import logging
from main import DSL2Py
from utils.log_config import setup_all_logs

# 配置日志（使用轮转日志，所有日志文件限制为 200MB）
setup_all_logs(max_mb=200, backup_count=5)

logger = logging.getLogger(__name__)


def test_simple_workflow():
    """测试简单工作流"""
    logger.info("开始测试简单工作流...")

    # 测试输入
    inputs = {
        'question': '什么是人工智能？'
    }

    try:
        # 执行工作流
        result = DSL2Py.quick_run(
            yaml_path='examples/simple_workflow.yml',
            inputs=inputs
        )

        logger.info("\n" + "=" * 60)
        logger.info("测试结果:")
        logger.info("=" * 60)
        logger.info(f"输入: {inputs}")
        logger.info(f"输出: {result}")

        return result

    except Exception as e:
        logger.error(f"测试失败: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    test_simple_workflow()
