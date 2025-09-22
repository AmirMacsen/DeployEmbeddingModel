import asyncio
import json

import aiohttp

url = "http://localhost:8000/embeddings"

data = {
    "text": "hello world"
}

async def get_embedding():
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data) as response:
            result = await response.json()
    return  result


async def main():
    results = await get_embedding()
    print(results)
    return results

if __name__ == '__main__':
    asyncio.run(main())
