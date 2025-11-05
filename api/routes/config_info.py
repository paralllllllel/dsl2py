"""配置信息路由

提供配置查看接口
"""

import logging
from fastapi import APIRouter
from ..config import config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/config", tags=["config"])


@router.get("/")
async def get_config():
    """获取当前配置信息

    Returns:
        配置信息
    """
    return {
        "status": "success",
        "config": config.summary()
    }
