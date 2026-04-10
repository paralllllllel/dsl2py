"""工作流缓存管理器

提供工作流Runner的缓存机制，避免每次请求都重新加载DSL文件
"""

import asyncio
import logging
from typing import Dict, Optional
from datetime import datetime
from backend.main import DSL2Py
from backend.db.repositories import get_repository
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

    async def get_or_create(self, workflow_key: str):
        """获取或创建工作流Runner（从数据库）

        Args:
            workflow_key: 工作流 key

        Returns:
            WorkflowRunner实例
        """
        async with self._lock:
            repo = get_repository()
            detail = repo.get_workflow(workflow_key)
            if not detail:
                raise FileNotFoundError(f"Workflow not found in database: {workflow_key}")
            cache_version = str(detail.version_no) if detail.version_no is not None else ""

            # 检查缓存是否存在且未过期
            if workflow_key in self._cache:
                cached = self._cache[workflow_key]

                # 如果版本未变化，直接返回缓存 runner
                if cached['version'] == cache_version:
                    logger.debug(f"Cache hit for workflow: {workflow_key}")
                    return cached['runner']
                logger.info(f"Cache expired for workflow: {workflow_key} (version changed)")

            # 缓存未命中或已过期，重新加载
            logger.info(f"Loading workflow from database: {workflow_key}")

            loop = asyncio.get_event_loop()
            runner = await loop.run_in_executor(
                None,
                DSL2Py.from_dsl,
                detail.dsl
            )

            # 存入缓存
            self._cache[workflow_key] = {
                'runner': runner,
                'version': cache_version,
                'loaded_at': datetime.now(),
                'access_count': 0
            }

            logger.info(f"Workflow cached: {workflow_key}")
            return runner

    async def execute(self, workflow_key: str, inputs: dict) -> dict:
        """执行工作流（使用缓存）

        Args:
            workflow_key: 工作流 key
            inputs: 输入参数

        Returns:
            执行结果
        """
        if not config.is_cache_enabled():
            logger.debug("Workflow cache is disabled, loading workflow from database each time")
            repo = get_repository()
            detail = repo.get_workflow(workflow_key)
            if not detail:
                raise FileNotFoundError(f"Workflow not found in database: {workflow_key}")
            loop = asyncio.get_event_loop()
            runner = await loop.run_in_executor(None, DSL2Py.from_dsl, detail.dsl)
            result = await loop.run_in_executor(None, runner.run, inputs)
            return result

        runner = await self.get_or_create(workflow_key)

        async with self._lock:
            if workflow_key in self._cache:
                self._cache[workflow_key]['access_count'] += 1

        runner.reset()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            runner.run,
            inputs
        )

        return result

    async def invalidate(self, workflow_key: str) -> bool:
        """使指定工作流的缓存失效

        Args:
            workflow_key: 工作流 key

        Returns:
            是否成功使缓存失效
        """
        async with self._lock:
            if workflow_key in self._cache:
                del self._cache[workflow_key]
                logger.info(f"Cache invalidated for workflow: {workflow_key}")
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
                    'workflow_key': path,
                    'loaded_at': info['loaded_at'].isoformat(),
                    'access_count': info['access_count'],
                    'version': info.get('version')
                })

            return stats


# 全局工作流缓存实例
workflow_cache = WorkflowCache()
