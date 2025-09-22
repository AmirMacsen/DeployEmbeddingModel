### 项目介绍

- 使用fastapi 构建web服务
- 使用uv管理python依赖
- 首次执行，使用modelscope下载模型
- 使用transformers加载模型
- 模型并发能力使用异步+多线程方式提升
- 使用dockerfile部署模型
- 提供embedding接口
- 提供接口测试脚本
- 使用aiohttp构建测试脚本

#### 构建镜像
```text
docker build -t embedding_server:v0.1 .
```
#### 运行镜像
```text
docker run -d -p 8000:8000 embedding_server:v0.1
```


