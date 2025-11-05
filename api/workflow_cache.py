"""工作流缓存管理器

提供工作流Runner的缓存机制，避免每次请求都重新加载DSL文件
"""

import asyncio
import logging
import os
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime
from main import DSL2Py
from .config import config

logger = logging.getLogger(__name__)


class WorkflowCache:
    """工作流缓存管理器

    缓存已加载的工作流Runner，减少DSL解析开销
    """

    def __init__(self):
        """初始化缓存管理器"""
        self._cache: Dict[str, dict] = {}
        self._lock = asyncio.Lock()

    async def get_or_create(self, workflow_path: str):
        """获取或创建工作流Runner

        Args:
            workflow_path: 工作流文件路径

        Returns:
            WorkflowRunner实例
        """
        async with self._lock:
            # 转换为绝对路径作为缓存key
            abs_path = str(Path(workflow_path).resolve())

            # 检查文件是否存在
            if not os.path.exists(abs_path):
                raise FileNotFoundError(f"Workflow file not found: {abs_path}")

            # 获取文件修改时间
            mtime = os.path.getmtime(abs_path)

            # 检查缓存是否存在且未过期
            if abs_path in self._cache:
                cached = self._cache[abs_path]

                # 如果文件未修改，直接返回缓存的runner
                if cached['mtime'] == mtime:
                    logger.debug(f"Cache hit for workflow: {workflow_path}")
                    return cached['runner']
                else:
                    logger.info(f"Cache expired for workflow: {workflow_path} (file modified)")

            # 缓存未命中或已过期，重新加载
            logger.info(f"Loading workflow from file: {workflow_path}")

            # 在线程池中执行（因为是同步I/O）
            loop = asyncio.get_event_loop()
            runner = await loop.run_in_executor(
                None,
                DSL2Py.from_yaml,
                abs_path
            )

            # 存入缓存
            self._cache[abs_path] = {
                'runner': runner,
                'mtime': mtime,
                'loaded_at': datetime.now(),
                'access_count': 0
            }

            logger.info(f"Workflow cached: {workflow_path}")
            return runner

    async def execute(self, workflow_path: str, inputs: dict) -> dict:
        """执行工作流（使用缓存）

        Args:
            workflow_path: 工作流文件路径
            inputs: 输入参数

        Returns:
            执行结果
        """
        # 检查是否启用缓存
        if not config.is_cache_enabled():
            logger.debug("Workflow cache is disabled, loading DSL each time")
            # 不使用缓存，每次都重新加载
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                DSL2Py.quick_run,
                workflow_path,
                inputs
            )
            return result

        # 使用缓存
        # 获取缓存的runner
        runner = await self.get_or_create(workflow_path)

        # 更新访问计数
        async with self._lock:
            abs_path = str(Path(workflow_path).resolve())
            if abs_path in self._cache:
                self._cache[abs_path]['access_count'] += 1

        # 重置context（清除上次执行的数据）
        runner.reset()

        # 在线程池中执行工作流
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            runner.run,
            inputs
        )

        return result

    async def invalidate(self, workflow_path: str) -> bool:
        """使指定工作流的缓存失效

        Args:
            workflow_path: 工作流文件路径

        Returns:
            是否成功使缓存失效
        """
        async with self._lock:
            abs_path = str(Path(workflow_path).resolve())
            if abs_path in self._cache:
                del self._cache[abs_path]
                logger.info(f"Cache invalidated for workflow: {workflow_path}")
                return True
            return False

    async def clear_all(self) -> int:
        """清空所有缓存

        Returns:
            清除的缓存条目数量
        """
        async with self._lock:
            count = len(self._cache)
            self._cache.clear()
            logger.info(f"All workflow cache cleared ({count} entries)")
            return count

    async def get_stats(self) -> dict:
        """获取缓存统计信息

        Returns:
            缓存统计信息
        """
        async with self._lock:
            stats = {
                'total_cached': len(self._cache),
                'workflows': []
            }

            for path, info in self._cache.items():
                stats['workflows'].append({
                    'path': path,
                    'loaded_at': info['loaded_at'].isoformat(),
                    'access_count': info['access_count'],
                    'mtime': datetime.fromtimestamp(info['mtime']).isoformat()
                })

            return stats


# 全局工作流缓存实例
workflow_cache = WorkflowCache()
