"""Задание 2. Простые числа на всех ядрах"""

import os
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from math import isqrt


def count_primes(start, end):
    """Сколько простых чисел на отрезке от start до end, не включая end."""
    start = max(start, 2)
    if start >= end:
        return 0

    # в каждом куске вычеркиваем кратные делителей до корня из последнего числа
    prime = [True] * (end - start)
    for d in range(2, isqrt(end - 1) + 1):
        first = start + (-start) % d  # первое кратное d в куске
        # меньшие кратные уже вычеркнули, а само d нужно оставить
        for number in range(max(first, d * d), end, d):
            prime[number - start] = False
    return sum(prime)


def count_in_pool(n, workers, parts, executor):
    # конец одного куска совпадает с началом следующего
    borders = [i * n // parts for i in range(parts + 1)]
    with executor(max_workers=workers) as pool:
        return sum(pool.map(count_primes, borders[:-1], borders[1:]))


if __name__ == '__main__':
    N = 5_000_000
    start = time.perf_counter()
    total = count_primes(0, N)
    print(f'Последовательно, {total} простых, {time.perf_counter() - start:.2f} с')
    assert total == 348_513

    for parts in (4, 100, 10_000):
        print('Количество кусков:', parts)
        for workers in (2, 4, os.cpu_count()):
            for executor in (ThreadPoolExecutor, ProcessPoolExecutor):
                start = time.perf_counter()
                result = count_in_pool(N, workers, parts, executor)
                print(f'{executor.__name__}, {workers}, {time.perf_counter() - start:.2f} с')
                assert result == total
