"""Задание 3. Надежный async-клиент"""

import time
import asyncio
import random


async def fake_api(request_id):
    delay = random.uniform(0.1, 2.0)
    await asyncio.sleep(delay)
    if random.random() < 0.1:
        raise ConnectionError(f"запрос {request_id}: сервер вернул 500")
    return {"id": request_id, "delay": round(delay, 2)}


async def fetch_with_retry(request_id):
    pauses = (0.1, 0.2, 0.4)
    retries = 0
    while True:
        try:
            result = await asyncio.wait_for(fake_api(request_id), timeout=1)
            return result, retries
        except (ConnectionError, asyncio.TimeoutError):
            if retries == len(pauses):
                return None, retries
            await asyncio.sleep(pauses[retries])
            retries += 1


async def main():
    sem = asyncio.Semaphore(5)

    async def limited_fetch(request_id):
        async with sem:
            return await fetch_with_retry(request_id)

    start = time.perf_counter()
    results = await asyncio.gather(*(limited_fetch(i) for i in range(50)))
    success = 0
    retries = 0
    for result, count in results:
        if result is not None:
            success += 1
        retries += count

    print('Успешных запросов:', success)
    print('Окончательно упало:', len(results) - success)
    print('Всего повторов:', retries)
    print(f'Общее время: {time.perf_counter() - start:.2f} с')


if __name__ == '__main__':
    asyncio.run(main())
