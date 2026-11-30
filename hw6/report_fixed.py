# Задание 3. Ревью кода от LLM

from collections import deque


def read_orders(path):
    """Лениво читает непустые строки заказов в формате user,amount"""
    with open(path, encoding='utf-8') as file:
        for line in file:
            stripped = line.strip()
            if stripped:
                yield stripped.split(',')


def totals_by_user(orders):
    """Возвращает сумму заказов по каждому пользователю"""
    result = {}
    for user, amount in orders:
        result[user] = result.get(user, 0) + float(amount)
    return result


def has_large_orders(orders, threshold=1000):
    """Проверяет наличие заказа дороже threshold"""
    return any(float(amount) > threshold for _, amount in orders)


def vip_over_limit(totals, vip_users, vip_limits):
    """Возвращает VIP-клиентов с заданным и превышенным лимитом"""
    return [
        user
        for user, limit in zip(vip_users, vip_limits)
        if totals.get(user, 0) > limit
    ]


def last_orders(path, n=5):
    """Возвращает последние n строк файла заказов"""
    with open(path, encoding='utf-8') as f:
        lines = deque(f, maxlen=n)
    return [line.strip() for line in lines]


def build_report(path, vip_users, vip_limits):
    """Строит тотчет по заказам за один проход по файлу"""
    count = 0
    totals = {}
    has_large = False
    for user, amount in read_orders(path):
        value = float(amount)
        count += 1
        totals[user] = totals.get(user, 0) + value
        has_large = has_large or value > 1000
    return {
        'orders': count,
        'totals': totals,
        'has_large': has_large,
        'vip_over_limit': vip_over_limit(totals, vip_users, vip_limits),
        'last': last_orders(path, 3),
    }
