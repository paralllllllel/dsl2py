"""日志配置模块

提供统一的日志配置，支持日志文件大小限制和自动轮转
"""

import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path

# 全局标志，防止重复配置
_logging_configured = False


def setup_logging(
    log_file: str = "api.log",
    max_bytes: int = 200 * 1024 * 1024,  # 200MB
    backup_count: int = 5,
    level: int = logging.INFO,
    format_string: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    force: bool = False
) -> logging.Logger:
    """配置日志系统

    Args:
        log_file: 日志文件路径（相对于项目根目录）
        max_bytes: 单个日志文件最大大小（字节），默认 200MB
        backup_count: 保留的备份文件数量，默认 5 个
        level: 日志级别，默认 INFO
        format_string: 日志格式字符串
        force: 是否强制重新配置（默认 False，如果已配置则跳过）

    Returns:
        配置好的根日志记录器
    """
    global _logging_configured

    # 如果已经配置过，且不是强制模式，直接返回
    if _logging_configured and not force:
        return logging.getLogger()

    # 获取项目根目录
    project_root = Path(__file__).resolve().parents[2]
    log_path = project_root / log_file

    # 确保日志目录存在
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # 创建日志格式器
    formatter = logging.Formatter(format_string)

    # 创建根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # 清除已有的处理器（避免重复配置）
    root_logger.handlers.clear()

    # 添加控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # 添加轮转文件处理器
    file_handler = RotatingFileHandler(
        filename=str(log_path),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    _logging_configured = True

    root_logger.info(f"日志系统已配置: {log_path}")
    root_logger.info(f"单个日志文件最大大小: {max_bytes / (1024 * 1024):.0f}MB")
    root_logger.info(f"保留备份文件数量: {backup_count}")

    return root_logger


def setup_multi_log_files(
    log_configs: list[dict],
    level: int = logging.INFO,
    format_string: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    force: bool = False
) -> logging.Logger:
    """配置多个日志文件

    Args:
        log_configs: 日志文件配置列表，每项包含 'file' 和可选的 'max_bytes', 'backup_count'
        level: 日志级别，默认 INFO
        format_string: 日志格式字符串
        force: 是否强制重新配置（默认 False，如果已配置则跳过）

    Returns:
        配置好的根日志记录器

    示例:
        log_configs = [
            {'file': 'api.log', 'max_bytes': 200*1024*1024, 'backup_count': 5},
            {'file': 'api_fixed.log', 'max_bytes': 200*1024*1024, 'backup_count': 5}
        ]
    """
    global _logging_configured

    # 如果已经配置过，且不是强制模式，直接返回
    if _logging_configured and not force:
        return logging.getLogger()

    # 获取项目根目录
    project_root = Path(__file__).resolve().parents[2]

    # 创建日志格式器
    formatter = logging.Formatter(format_string)

    # 创建根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # 清除已有的处理器（避免重复配置）
    root_logger.handlers.clear()

    # 添加控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # 为每个日志文件添加轮转处理器
    for config in log_configs:
        log_file = config['file']
        max_bytes = config.get('max_bytes', 200 * 1024 * 1024)  # 默认 200MB
        backup_count = config.get('backup_count', 5)

        log_path = project_root / log_file

        # 确保日志目录存在
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # 添加轮转文件处理器
        file_handler = RotatingFileHandler(
            filename=str(log_path),
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

        root_logger.info(f"日志文件已配置: {log_path} (最大: {max_bytes / (1024 * 1024):.0f}MB, 备份: {backup_count})")

    _logging_configured = True

    return root_logger


# 便捷函数：为常见日志文件快速配置
def setup_api_logging(max_mb: int = 200, backup_count: int = 5) -> logging.Logger:
    """快速配置 API 日志（api.log 和 api_fixed.log）

    Args:
        max_mb: 单个日志文件最大大小（MB），默认 200MB
        backup_count: 保留的备份文件数量，默认 5 个

    Returns:
        配置好的根日志记录器
    """
    max_bytes = max_mb * 1024 * 1024

    log_configs = [
        {'file': 'api.log', 'max_bytes': max_bytes, 'backup_count': backup_count},
        {'file': 'api_fixed.log', 'max_bytes': max_bytes, 'backup_count': backup_count}
    ]

    return setup_multi_log_files(log_configs)


def setup_all_logs(max_mb: int = 200, backup_count: int = 5) -> logging.Logger:
    """配置所有项目日志文件（推荐使用）

    统一配置所有日志文件，包括：
    - logs/api.log: API 服务日志
    - logs/api_fixed.log: API 固定日志
    - logs/api_test.log: 测试日志
    - logs/main.log: 主程序日志

    Args:
        max_mb: 单个日志文件最大大小（MB），默认 200MB
        backup_count: 保留的备份文件数量，默认 5 个

    Returns:
        配置好的根日志记录器
    """
    max_bytes = max_mb * 1024 * 1024

    log_configs = [
        {'file': 'logs/api.log', 'max_bytes': max_bytes, 'backup_count': backup_count},
        {'file': 'logs/api_fixed.log', 'max_bytes': max_bytes, 'backup_count': backup_count},
        {'file': 'logs/api_test.log', 'max_bytes': max_bytes, 'backup_count': backup_count},
        {'file': 'logs/api_new.log', 'max_bytes': max_bytes, 'backup_count': backup_count},
        {'file': 'logs/main.log', 'max_bytes': max_bytes, 'backup_count': backup_count}
    ]

    return setup_multi_log_files(log_configs)
