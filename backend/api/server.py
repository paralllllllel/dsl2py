"""FastAPI 服务器

DSL2Py 工作流引擎的 REST API 服务
"""

import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from .routes import workflow, status, admin, cache, config_info, editor, agent, chat
from backend.utils.log_config import setup_all_logs

# 配置日志（使用轮转日志，所有日志文件限制为 200MB）
setup_all_logs(max_mb=200, backup_count=5)

logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="DSL2Py API",
    description="轻量级工作流引擎 REST API 服务",
    version="0.2.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 注册路由
app.include_router(workflow.router)
app.include_router(status.router)
app.include_router(admin.router)
app.include_router(cache.router)
app.include_router(config_info.router)
app.include_router(editor.router)
app.include_router(agent.router)
app.include_router(chat.router)

frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/editor-ui", StaticFiles(directory=frontend_dist, html=True), name="editor-ui")


# 根路径
@app.get("/", tags=["root"])
async def root():
    """API 根路径

    返回服务基本信息
    """
    return {
        "name": "DSL2Py API",
        "version": "0.2.0",
        "description": "轻量级工作流引擎 REST API 服务",
        "docs": "/docs",
        "health": "/health"
    }


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理器

    捕获所有未处理的异常并返回统一格式的错误响应
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": "An internal server error occurred",
            "detail": str(exc)
        }
    )


# 启动事件
@app.on_event("startup")
async def startup_event():
    """应用启动时执行"""
    logger.info("=" * 60)
    logger.info("DSL2Py API Server Starting...")
    logger.info("=" * 60)
    logger.info("API Documentation: http://localhost:8000/docs")
    logger.info("Health Check: http://localhost:8000/health")
    logger.info("=" * 60)


# 关闭事件
@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时执行"""
    logger.info("DSL2Py API Server Shutting Down...")
