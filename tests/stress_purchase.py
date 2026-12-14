# Этот скрипт для "Проблема 1. Состояние гонки"

import asyncio
import aiohttp

URL = "http://localhost:8003/purchase"
BODY = {"user_id": 2, "ticket_id": 2}
N = 10
TIMEOUT = 15


async def send(session, i):
    try:
        async with session.post(URL, json=BODY, timeout=TIMEOUT) as r:
            return r.status, await r.text()
    except Exception as e:
        return "ERR", f"{type(e).__name__}: {e}"


async def main():
    async with aiohttp.ClientSession() as session:
        results = await asyncio.gather(*[send(session, i) for i in range(N)])

    for status, body in results:
        print(status, body)

    success = sum(1 for s, _ in results if isinstance(s, int) and 200 <= s < 300)
    print(f"\nsuccess: {success} / {N}")


asyncio.run(main())