"""API服务配置

集中管理API服务的配置参数
"""

import os
import configparser
from pathlib import Path
from typing import Optional


class APIConfig:
    """API服务配置类"""

    def __init__(self):
        """初始化配置，从config.ini读取"""
        self._load_config()

    def _load_config(self):
        """从config.ini加载配置"""
        # 获取项目根目录
        project_root = Path(__file__).resolve().parents[2]
        config_path = project_root / "config.ini"

        # 默认值
        self.DEFAULT_WORKFLOW = 'template.yml'
        self.ENABLE_WORKFLOW_CACHE = True
        self.HOST = '0.0.0.0'
        self.PORT = 8000
        self.WORKERS = 2
        self.LOG_LEVEL = 'INFO'
        self.LOG_MAX_MB = 200
        self.LOG_BACKUP_COUNT = 5

        # 读取配置文件
        if config_path.exists():
            config = configparser.ConfigParser()
            config.read(config_path, encoding='utf-8')

            # 读取工作流配置
            if 'workflow' in config:
                workflow_section = config['workflow']
                self.DEFAULT_WORKFLOW = workflow_section.get('default_workflow', 'template.yml')

            # 读取API配置
            if 'api' in config:
                api_section = config['api']
                self.ENABLE_WORKFLOW_CACHE = api_section.get('enable_workflow_cache', 'true').lower() == 'true'
                self.HOST = api_section.get('host', '0.0.0.0')
                self.PORT = int(api_section.get('port', '8000'))
                self.WORKERS = int(api_section.get('workers', '2'))

            # 读取日志配置
            if 'logging' in config:
                log_section = config['logging']
                self.LOG_LEVEL = log_section.get('level', 'INFO').upper()
                self.LOG_MAX_MB = int(log_section.get('max_mb', '200'))
                self.LOG_BACKUP_COUNT = int(log_section.get('backup_count', '5'))

        # 环境变量优先级更高
        self.DEFAULT_WORKFLOW = os.getenv('DEFAULT_WORKFLOW', self.DEFAULT_WORKFLOW)
        self.ENABLE_WORKFLOW_CACHE = os.getenv('ENABLE_WORKFLOW_CACHE', str(self.ENABLE_WORKFLOW_CACHE)).lower() == 'true'
        self.HOST = os.getenv('API_HOST', self.HOST)
        self.PORT = int(os.getenv('API_PORT', str(self.PORT)))
        self.WORKERS = int(os.getenv('API_WORKERS', str(self.WORKERS)))
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', self.LOG_LEVEL)
        self.LOG_MAX_MB = int(os.getenv('LOG_MAX_MB', str(self.LOG_MAX_MB)))
        self.LOG_BACKUP_COUNT = int(os.getenv('LOG_BACKUP_COUNT', str(self.LOG_BACKUP_COUNT)))

    def get_default_workflow(self) -> str:
        """获取默认工作流路径"""
        return self.DEFAULT_WORKFLOW

    def is_cache_enabled(self) -> bool:
        """检查缓存是否启用"""
        return self.ENABLE_WORKFLOW_CACHE

    def summary(self) -> dict:
        """获取配置摘要"""
        return {
            'default_workflow': self.DEFAULT_WORKFLOW,
            'workflow_cache': self.ENABLE_WORKFLOW_CACHE,
            'host': self.HOST,
            'port': self.PORT,
            'workers': self.WORKERS,
            'log_level': self.LOG_LEVEL,
            'log_max_mb': self.LOG_MAX_MB,
            'log_backup_count': self.LOG_BACKUP_COUNT,
        }


# 导出配置实例（单例）
config = APIConfig()
