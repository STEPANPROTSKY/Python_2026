"""Задание 1. Параллельный загрузчик"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import random
import time


def fetch(url):
    time.sleep(random.uniform(0.1, 0.5))
    if random.random() < 0.1:
        raise ConnectionError(f"не удалось загрузить {url}")
    return len(url) * 100  # «размер страницы»


def download_all(urls, max_workers):
    results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        # загрузки заканчиваются в разном порядке, поэтому запоминаем адрес каждой
        futures = {pool.submit(fetch, url): url for url in urls}
        for future in as_completed(futures):
            url = futures[future]
            try:
                results[url] = future.result()
            except ConnectionError as e:
                results[url] = f'error: {e}'
    return results


if __name__ == '__main__':
    urls = [f'https://example.com/page/{i}' for i in range(50)]
    for workers in (1, 5, 20, 50):
        start = time.perf_counter()
        results = download_all(urls, workers)
        print(f'Потоков: {workers}, адресов: {len(results)}, {time.perf_counter() - start:.2f} с')
