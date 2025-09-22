# 阶段1：基础镜像
FROM python:3.12-slim AS base

# 环境变量配置
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=off
ENV PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
ENV PIP_TRUSTED_HOST=pypi.tuna.tsinghua.edu.cn
ENV HOME=/root

WORKDIR /app


# 阶段2：安装依赖（基于requirements.txt）
FROM base AS deps

COPY requirements.txt ./

# 安装依赖到/vendor目录（root权限下安装）
RUN pip install --upgrade pip \
    && pip install --target=/app/vendor torch==2.8.0 torchvision==0.23.0 \
       --index-url https://download.pytorch.org/whl/cu128 \
    && pip install --target=/app/vendor -r requirements.txt --no-deps


# 阶段3：运行环境（使用root用户，最大权限）
FROM base AS runner

# 复制依赖和代码
COPY --from=deps /app/vendor /app/vendor
COPY . .

# 配置Python路径
ENV PYTHONPATH=/app/vendor

# 关键：不创建非root用户，直接使用root运行（最大权限）
# 放宽/app目录权限（确保所有文件可读写）
RUN chmod -R 777 /app

# 暴露端口
EXPOSE 8000

# 启动命令（root用户运行）
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
