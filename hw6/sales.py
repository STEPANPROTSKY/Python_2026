# Задание 1. Ленивая обработка выгрузки продаж

from heapq import nlargest
from itertools import groupby


def read_sales(path, errors=None):
    """генератор словарей со строк CSV файла продаж
    
    Формат: первая непустая и не-комментарная строка это заголовок
            date,category,product,qty,price
    
    Пропускает: строки с # в начале, пустые строки
    Собирает ошибки: неправильное число полей, нечисловые qty/price
    
    Args:
        path: путь до файла
        errors: если передан список, добавляет туда пары (номер_строки, текст_строки)
    
    Yields:
        dict: {'date': str, 'category': str, 'product': str, 'qty': int, 'price': float}
    """
    header_seen = False
    
    with open(path, encoding='utf-8') as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip('\n')
            
            # пропускаем комментарии и пустые строки
            if not line or line.startswith('#'):
                continue
            
            # первая непустая и не-комментарная строка - заголовок
            if not header_seen:
                header_seen = True
                continue
            
            # разбираем строку
            parts = line.split(',')
            if len(parts) != 5:
                if errors is not None:
                    errors.append((lineno, line))
                continue
            
            date, category, product, qty_str, price_str = parts
            
            # проверяем qty и price
            try:
                qty = int(qty_str)
                price = float(price_str)
            except ValueError:
                if errors is not None:
                    errors.append((lineno, line))
                continue
            
            yield {
                'date': date,
                'category': category,
                'product': product,
                'qty': qty,
                'price': price,
            }


def daily_revenue(rows):
    """генератор пар (дата, выручка_за_день).
    
    Использует упорядоченность файла по датам для группировки через groupby
    Выручка за день = sum(qty * price), округлена до 2 знаков
    Args:
        rows: генератор/итерируемое со словарями из read_sales
    
    Yields:
        tuple: (дата, выручка)
    """
    for date, group in groupby(rows, key=lambda r: r['date']):
        revenue = sum(r['qty'] * r['price'] for r in group)
        yield (date, round(revenue, 2))


def running_revenue(daily):
    """генератор пар (дата, кумулятивная_выручка).
    
    Args:
        daily: генератор пар из daily_revenue
    
    Yields:
        tuple: (дата, накопленная_выручка)
    """
    total = 0
    for date, revenue in daily:
        total += revenue
        yield (date, total)


def revenue_by_category(rows):
    """словарь {категория: сумма_выручки}.
    
    Финальная агрегация (не генератор), возвращает словарь
    Args:
        rows: генератор/итерируемое со словарями из read_sales
    
    Returns:
        dict: {категория: выручка}
    """
    result = {}
    for row in rows:
        category = row['category']
        revenue = row['qty'] * row['price']
        result[category] = result.get(category, 0) + revenue
    
    return result


def best_days(daily, n=3):
    """список top-n самых прибыльных дней
    Использует heapq.nlargest для эффективности:
    без полной сортировки всех дней, нужно только top-n
    Args:
        daily: генератор пар (дата, выручка) из daily_revenue
        n: количество дней
    
    Returns:
        list: список пар (дата, выручка), отсортированный по выручке убыванию
    """
    return nlargest(n, daily, key=lambda x: x[1])


if __name__ == '__main__':
    import types
    import tracemalloc
    from datetime import date, timedelta
    import random

    # тестовые данные
    SAMPLE = '''# выгрузка продаж
date,category,product,qty,price

2026-10-01,books,Dune,2,500
2026-10-01,food,tea,3,120.5
2026-10-02,books,Solaris,1,450
# комментарий посреди файла
2026-10-02,food,coffee,много,300
2026-10-02,toys,ball,4,250
2026-10-03,food,tea,10,120.5
2026-10-03,books,Dune
'''

    with open('sales_sample.csv', 'w', encoding='utf-8') as f:
        f.write(SAMPLE)

    errors = []
    rows = list(read_sales('sales_sample.csv', errors))
    assert len(rows) == 5
    assert rows[1] == {'date': '2026-10-01', 'category': 'food', 'product': 'tea', 'qty': 3, 'price': 120.5}
    assert [no for no, _ in errors] == [8, 11]

    daily = list(daily_revenue(read_sales('sales_sample.csv')))
    assert daily == [('2026-10-01', 1361.5), ('2026-10-02', 1450.0), ('2026-10-03', 1205.0)]
    assert list(running_revenue(iter(daily))) == [
        ('2026-10-01', 1361.5), ('2026-10-02', 2811.5), ('2026-10-03', 4016.5)]
    assert revenue_by_category(read_sales('sales_sample.csv')) == {
        'books': 1450.0, 'food': 1566.5, 'toys': 1000.0}
    assert best_days(daily_revenue(read_sales('sales_sample.csv')), 2) == [
        ('2026-10-02', 1450.0), ('2026-10-01', 1361.5)]
    assert isinstance(read_sales('sales_sample.csv'), types.GeneratorType)
    assert isinstance(daily_revenue([]), types.GeneratorType)

    # большой файл и замер памяти
    def make_big(path='sales_big.csv', days=365, rows_per_day=3000):
        random.seed(0)
        cats = {
            'books': ['Dune', 'Solaris'],
            'food': ['tea', 'coffee'],
            'toys': ['ball', 'lego']
        }
        start = date(2025, 1, 1)
        with open(path, 'w', encoding='utf-8') as f:
            f.write('date,category,product,qty,price\n')
            for d in range(days):
                day = (start + timedelta(days=d)).isoformat()
                for _ in range(rows_per_day):
                    c = random.choice(list(cats))
                    qty = random.randint(1, 5) if random.random() > 0.001 else 'oops'
                    f.write(f'{day},{c},{random.choice(cats[c])},{qty},{random.randint(50, 900)}\n')

    make_big()

    tracemalloc.start()
    best_big = best_days(daily_revenue(read_sales('sales_big.csv')), 10)
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    peak_mb = peak / 1024 / 1024
    assert peak_mb < 1, f"пик памяти {peak_mb:.2f} МБ должен быть < 1 МБ"

    print('все тесты passed')


# почему daily_revenue требует упорядоченного файла?
# daily_revenue использует itertools.groupby, который группирует только соседние
# элементы с одинаковым ключом (лекция 6, ленивые вычисления и пайплайны)
# 
# если файл упорядочен по датам: 2026-10-01, 2026-10-01, 2026-10-02, 2026-10-02
# groupby выдаст две группыы: (2026-10-01, [два заказа]) и (2026-10-02, [два заказа])
# результат правильный
#
# если файл не упорядочен: 2026-10-01, 2026-10-02, 2026-10-01
# groupby выдаст три группы: (2026-10-01, [один заказ]), (2026-10-02, [один заказ]),
# (2026-10-01, [один заказ]). одна дата будет разбита на две отдельные группы
# и пик памяти остается O(1) за раз, но результат будет неправильный
#
# решение на неупорядоченном файле:
# - использовать словарь (revenue_by_category) для накопления сумм вместо groupby
# пик памяти O(число уникальных дат), в худшем случае 365 дней * размер записи, что все еще O(1) практически
# - или предварительно сортировать файл на диск (дорого)
# - или передать в daily_revenue весь список (потребует O(весь файл) памяти)
#
# текущее решение работает за O(1) памяти благодаря генераторам
