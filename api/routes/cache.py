"""缓存管理路由

提供工作流缓存的管理接口
"""

import logging
from fastapi import APIRouter, HTTPException
from ..workflow_cache import workflow_cache

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/cache", tags=["cache"])


@router.get("/stats")
async def get_cache_stats():
    """获取缓存统计信息

    Returns:
        缓存统计信息
    """
    stats = await workflow_cache.get_stats()
    return stats


@router.post("/invalidate/{workflow_name}")
async def invalidate_workflow_cache(workflow_name: str):
    """使指定工作流的缓存失效

    Args:
        workflow_name: 工作流文件名（如 template.yml）

    Returns:
        操作结果
    """
    workflow_path = f"{workflow_name}"
    success = await workflow_cache.invalidate(workflow_path)

    if success:
        return {
            "status": "success",
            "message": f"Cache invalidated for workflow: {workflow_name}"
        }
    else:
        return {
            "status": "not_found",
            "message": f"No cache found for workflow: {workflow_name}"
        }


@router.post("/clear")
async def clear_all_cache():
    """清空所有工作流缓存

    Returns:
        清除的缓存条目数量
    """
    count = await workflow_cache.clear_all()
    return {
        "status": "success",
        "message": f"Cleared {count} cached workflows"
    }
