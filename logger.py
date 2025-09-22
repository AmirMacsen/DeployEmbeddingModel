from loguru import logger
import sys
from pathlib import Path
from fastapi import Request, FastAPI
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import time
import traceback


# ------------------------------
# 1. 日志配置（初始化时调用）
# ------------------------------
def init_logger(
        app: FastAPI,
        log_dir: str = "logs",
        level: str = "INFO",
        rotation: str = "100 MB",  # 日志文件达到 100MB 自动轮转
        retention: str = "7 days",  # 保留 7 天日志
        format: str = None
):
    """初始化 Loguru 日志配置，并与 FastAPI 集成"""
    # 创建日志目录
    Path(log_dir).mkdir(parents=True, exist_ok=True)

    # 自定义日志格式（包含时间、级别、模块、消息、进程/线程）
    if not format:
        format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>\n"
            "{exception}"  # 异常信息（发生错误时显示）
        )

    # 移除默认控制台输出（避免重复）
    logger.remove()

    # 添加控制台输出（开发环境用，带颜色）
    logger.add(
        sys.stdout,
        level=level,
        format=format,
        colorize=True,  # 控制台输出彩色日志
        enqueue=True  # 异步写入，避免阻塞
    )

    # 添加文件输出（生产环境用，无颜色，自动轮转）
    logger.add(
        f"{log_dir}/fastapi_{{time:YYYYMMDD}}.log",
        level=level,
        format=format,
        rotation=rotation,
        retention=retention,
        encoding="utf-8",
        enqueue=True
    )

    # ------------------------------
    # 2. 集成 FastAPI 生命周期
    # ------------------------------
    @app.on_event("startup")
    def startup_event():
        logger.info("FastAPI 应用启动成功")

    @app.on_event("shutdown")
    def shutdown_event():
        logger.info("FastAPI 应用关闭")

    # ------------------------------
    # 3. 中间件：捕获请求日志（包含路径、方法、耗时等）
    # ------------------------------
    class LoggingMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next) -> Response:
            # 记录请求开始时间
            start_time = time.time()

            # 记录请求信息
            logger.info(
                f"收到请求 | 方法: {request.method} | 路径: {request.url.path} | "
                f"客户端: {request.client.host if request.client else 'unknown'}"
            )

            try:
                # 处理请求
                response = await call_next(request)
                # 计算耗时
                process_time = time.time() - start_time
                # 记录响应信息
                logger.info(
                    f"返回响应 | 状态码: {response.status_code} | 耗时: {process_time:.6f}s"
                )
                return response
            except Exception as e:
                # 记录异常信息
                process_time = time.time() - start_time
                logger.error(
                    f"请求处理失败 | 方法: {request.method} | 路径: {request.url.path} | "
                    f"耗时: {process_time:.6f}s | 异常: {str(e)}\n{traceback.format_exc()}"
                )
                raise  # 继续抛出异常，让 FastAPI 处理（如返回 500）

    # 注册中间件
    app.add_middleware(LoggingMiddleware)

    return logger
