import asyncio
import time
from datetime import datetime
from loguru import logger
import aiohttp
from tqdm import tqdm

# 日志配置：直接使用extra中的request_id（确保所有日志都有该字段）
logger.add(
    "concurrent_test.log",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | 请求ID:{extra[request_id]} | {message}",
    level="INFO",
    rotation="10 MB"
)

# 测试参数
data = {
    "text": ["hello world", "hello world"]
}
url = "http://localhost:8000/embeddings"
CONCURRENT_COUNT = 100


async def get_embedding(request_id: int):
    # 单个请求日志：绑定具体request_id
    with logger.contextualize(request_id=request_id):
        start_time = time.perf_counter()
        try:
            logger.info("开始发送请求")
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, timeout=10) as response:
                    response_time = time.perf_counter() - start_time
                    if response.status == 200:
                        logger.success(
                            f"成功 | 状态码: {response.status} | 耗时: {response_time:.4f}s"
                        )
                        return {"request_id": request_id, "success": True}
                    else:
                        logger.error(
                            f"失败 | 状态码: {response.status} | 耗时: {response_time:.4f}s"
                        )
                        return {"request_id": request_id, "success": False}
        except Exception as e:
            logger.exception(f"异常 | 耗时: {time.perf_counter() - start_time:.4f}s")
            return {"request_id": request_id, "success": False}


async def main():
    # 全局日志：显式绑定request_id=N/A
    logger.bind(request_id="N/A").info(f"===== 测试开始 | 总请求数: {CONCURRENT_COUNT} =====")

    tasks = [get_embedding(i) for i in range(CONCURRENT_COUNT)]
    results = []
    for f in tqdm(asyncio.as_completed(tasks), total=CONCURRENT_COUNT):
        results.append(await f)

    # 汇总日志：显式绑定request_id=N/A
    success = sum(1 for r in results if r["success"])
    logger.bind(request_id="N/A").info(f"===== 测试结束 | 成功率: {success / CONCURRENT_COUNT:.2%} =====")


if __name__ == '__main__':
    asyncio.run(main())
