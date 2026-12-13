"""Проверки к заданиям 1–3"""

import asyncio
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

import async_client
import download
from primes import count_primes, count_in_pool


def test_download_success(monkeypatch):
    def fetch(url):
        return len(url) * 100

    monkeypatch.setattr(download, 'fetch', fetch)
    assert download.download_all(['abc'], 1) == {'abc': 300}


def test_download_error(monkeypatch):
    def fetch(url):
        raise ConnectionError(f'не удалось загрузить {url}')

    monkeypatch.setattr(download, 'fetch', fetch)
    result = download.download_all(['abc'], 1)
    assert result['abc'] == 'error: не удалось загрузить abc'


def test_download_all_urls(monkeypatch):
    def fetch(url):
        if url == 'bb':
            raise ConnectionError('нет связи')
        return len(url) * 100

    monkeypatch.setattr(download, 'fetch', fetch)
    result = download.download_all(['a', 'bb', 'ccc'], 2)
    assert result == {'a': 100, 'bb': 'error: нет связи', 'ccc': 300}


def test_count_primes():
    assert count_primes(0, 100) == 25
    assert count_primes(0, 1_000_000) == 78_498
    assert count_primes(2, 3) == 1
    assert count_primes(10, 11) == 0


def test_same_result():
    n = 1000
    # 1000 не делится на 7 нацело, проверяем и последний кусок
    total = count_primes(0, n)
    assert count_in_pool(n, 2, 7, ThreadPoolExecutor) == total
    assert count_in_pool(n, 2, 7, ProcessPoolExecutor) == total


def test_request_limit(monkeypatch):
    active = 0
    maximum = 0
    calls = []

    async def fake_api(request_id):
        nonlocal active, maximum
        calls.append(request_id)
        active += 1
        maximum = max(maximum, active)
        await asyncio.sleep(0)  # даем остальным запросам начаться
        active -= 1
        return {'id': request_id}

    monkeypatch.setattr(async_client, 'fake_api', fake_api)
    asyncio.run(async_client.main())
    assert sorted(calls) == list(range(50))
    assert 1 < maximum <= 5


def test_retry(monkeypatch):
    calls = 0

    async def fake_api(request_id):
        nonlocal calls
        calls += 1
        if calls < 3:
            raise ConnectionError('нет связи')
        return {'id': request_id}

    monkeypatch.setattr(async_client, 'fake_api', fake_api)
    result, retries = asyncio.run(async_client.fetch_with_retry(7))
    assert result == {'id': 7}
    assert calls == 3 and retries == 2


def test_retry_limit(monkeypatch):
    pauses = []

    async def fake_api(request_id):
        raise asyncio.TimeoutError

    async def sleep(seconds):
        pauses.append(seconds)

    monkeypatch.setattr(async_client, 'fake_api', fake_api)
    monkeypatch.setattr(asyncio, 'sleep', sleep)
    result, retries = asyncio.run(async_client.fetch_with_retry(7))
    assert result is None and retries == 3
    assert pauses == [0.1, 0.2, 0.4]
