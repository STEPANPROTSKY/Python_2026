"""Задание 1. Функция очистки заказов"""

import pandas as pd


def clean_orders(raw):
    orders = raw.copy()
    orders['created_at'] = pd.to_datetime(orders['created_at'], errors='coerce')
    orders['city'] = orders['city'].str.strip().str.title()
    orders['status'] = orders['status'].str.strip().str.lower()
    orders['quantity'] = pd.to_numeric(orders['quantity'], errors='coerce')
    orders['price'] = (orders['price'].astype(str)
                       .str.replace(r'[^\d,.-]', '', regex=True)
                       .str.replace(',', '.', regex=False)
                       .pipe(pd.to_numeric, errors='coerce'))

    # если от названия города после strip ничего не осталось, это тоже пропуск
    orders = orders.dropna(subset=['created_at', 'city', 'quantity', 'price'])
    valid = orders.loc[(orders['city'] != '') &
                       (orders['quantity'] > 0) & (orders['price'] > 0)].copy()
    valid['revenue'] = valid['quantity'] * valid['price']
    return valid.reset_index(drop=True)


if __name__ == '__main__':
    raw = pd.DataFrame({
        'order_id': [101, 102, 103, 104, 105],
        'created_at': ['2026-10-01', '2026-10-02', '2026-10-03', 'неизвестно', '2026-10-05'],
        'city': [' Москва ', 'санкт-петербург', 'Казань', 'Москва', None],
        'category': ['книги', 'игры', 'книги', 'игры', 'книги'],
        'quantity': ['2', '1', '-', '3', '1'],
        'price': ['1 250 ₽', '990 ₽', '800 ₽', '0 ₽', '500 ₽'],
        'status': [' Оплачен ', 'ОПЛАЧЕН', 'оплачен', 'отменен', 'оплачен'],
        'customer_id': [1, 2, 3, 4, 5],
    })
    source = raw.copy(deep=True)
    clean = clean_orders(raw)

    assert raw.equals(source)
    assert clean['order_id'].tolist() == [101, 102]
    assert clean['city'].tolist() == ['Москва', 'Санкт-Петербург']
    assert clean['status'].tolist() == ['оплачен', 'оплачен']
    assert clean['revenue'].tolist() == [2500, 990]
    assert str(clean['created_at'].dtype).startswith('datetime64')

    # свои проверки
    raw['created_at'] = '2026-10-01'
    raw['city'] = ['Москва', '   ', 'Казань', 'Москва', ' казань ']
    raw['quantity'] = ['0', '1', '-1', '3', '2']
    raw['price'] = ['100', '100', '100', '0 ₽', '1 200,50 ₽']
    clean = clean_orders(raw)
    assert clean.index.tolist() == [0]
    assert clean['order_id'].tolist() == [105]
    assert clean['revenue'].tolist() == [2401]
    print('clean_orders: все проверки пройдены')
