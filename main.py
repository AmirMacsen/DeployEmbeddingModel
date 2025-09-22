import asyncio
from concurrent.futures.thread import ThreadPoolExecutor
from typing import Union, List

import torch
from fastapi import FastAPI, HTTPException
from fastapi.requests import Request
from pydantic import field_validator, BaseModel

# 模型下载, 下载到当前目录下
from modelscope import snapshot_download
from transformers import AutoTokenizer, AutoModel

from logger import init_logger

snapshot_download('BAAI/bge-large-zh-v1.5', cache_dir="/app/cache")

class TextData(BaseModel):
    text: Union[str, List[str]]
    @field_validator("text")
    def validate_text(cls, v):
        if isinstance(v, str):
            return [v]
        elif isinstance(v, list):
            return v
        else:
            raise ValueError("Invalid input type. Input must be a string or a list of strings.")

app = FastAPI()

logger = init_logger(app)

model_path = "/app/cache/BAAI/bge-large-zh-v1___5"

# 加载分词器和模型
tokenizer = AutoTokenizer.from_pretrained(model_path)
model = AutoModel.from_pretrained(model_path)

# 模型迁移到GPU，并启用评估模式
device = "cuda" if torch.cuda.is_available() else "cpu"
model.to(device)
model.eval()


async def async_compute_embeddings(texts: List[str]):
    """
    异步计算文本列表的句子嵌入
    :param texts:
    :return:
    """
    # 获取当前的事件循环
    try:
        loop = asyncio.get_running_loop()
        with ThreadPoolExecutor() as pool:
            encoded_input = await loop.run_in_executor(pool, lambda: tokenizer(texts,
                                                                               padding=True,
                                                                               truncation=True,
                                                                               return_tensors="pt",
                                                                                max_length=1024).to(device))
            with torch.no_grad():
                outputs = await loop.run_in_executor(pool, lambda: model(**encoded_input))
                sentence_embeddings = outputs[0][:, 0]
                sentence_embeddings = torch.nn.functional.normalize(sentence_embeddings, p=2, dim=1)
            return sentence_embeddings.cpu().numpy().tolist()
    except Exception as e:
        logger.error(f"compute embeddings error, {str(e)}")


@app.post("/embeddings")
async def get_embeddings(request:Request, text_data:TextData)-> dict:
    try:
        request_body = await request.json()
        logger.info(f"Received request: {request_body}")
        # 异步计算文本的嵌入表示，并等待结果
        embeddings = await async_compute_embeddings(text_data.text)
        return {"embeddings": embeddings}
    except Exception as e:
        logger.error(f"Error processing request: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

