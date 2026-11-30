# Задание 3. Ревью кода от LLM

import importlib
import sys
import tempfile
import tracemalloc
from pathlib import Path


module = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else 'report_fixed')


def write_orders(contents):
    file = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', delete=False)
    with file:
        file.write(contents)
    return Path(file.name)


def test_read_orders_keeps_file_open():
    path = write_orders('anna,100\n')
    try:
        assert list(module.read_orders(path)) == [['anna', '100']]
    finally:
        path.unlink()


def test_totals_combine_non_adjacent_users():
    orders = [['anna', '100'], ['bob', '50'], ['anna', '700']]
    assert module.totals_by_user(orders) == {'anna': 800.0, 'bob': 50.0}


def test_has_large_orders_checks_contents():
    orders = [['anna', '100'], ['bob', '50']]
    assert module.has_large_orders(orders) is False


def test_build_report_counts_orders():
    path = write_orders('anna,100\nbob,50\nanna,700\nkate,300\nbob,30\n')
    try:
        report = module.build_report(path, ['anna', 'bob', 'kate'], [500, 10])
        assert report['orders'] == 5
    finally:
        path.unlink()


def test_build_report_calculates_totals():
    path = write_orders('anna,100\nbob,50\nanna,700\nkate,300\nbob,30\n')
    try:
        report = module.build_report(path, ['anna', 'bob', 'kate'], [500, 10])
        assert report['totals'] == {'anna': 800.0, 'bob': 80.0, 'kate': 300.0}
    finally:
        path.unlink()


def test_build_report_calculates_large_orders():
    path = write_orders('anna,1500\n')
    try:
        report = module.build_report(path, [], [])
        assert report['has_large'] is True
    finally:
        path.unlink()


def test_last_orders_uses_bounded_memory():
    path = write_orders(('anna,100\n' * 200_000))
    try:
        tracemalloc.start()
        result = module.last_orders(path, 3)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert result == ['anna,100'] * 3
        assert peak < 1_000_000
    finally:
        path.unlink()


if __name__ == '__main__':
    for test in (
        test_read_orders_keeps_file_open,
        test_totals_combine_non_adjacent_users,
        test_has_large_orders_checks_contents,
        test_build_report_counts_orders,
        test_build_report_calculates_totals,
        test_build_report_calculates_large_orders,
        test_last_orders_uses_bounded_memory,
    ):
        test()
    print('all tests passed')
