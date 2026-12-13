"""Задание 3*. Выручка по месяцам и категориям"""

import pandas as pd


def monthly_category_pivot(orders):
    paid = orders.query("status == 'оплачен'").copy()
    paid['month'] = paid['created_at'].dt.to_period('M')
    return pd.pivot_table(
        paid,
        index='month',
        columns='category',
        values='revenue',
        aggfunc='sum',
        fill_value=0,
    )


if __name__ == '__main__':
    orders = pd.DataFrame({
        'created_at': pd.to_datetime(['2026-10-01', '2026-10-05', '2026-10-10',
                                      '2026-11-01', '2026-11-03', '2026-11-05']),
        'category': ['книги', 'книги', 'техника', 'книги', 'техника', 'дом'],
        'status': ['оплачен', 'оплачен', 'оплачен', 'оплачен', 'отменен', 'оплачен'],
        'revenue': [500, 300, 2500, 1200, 5000, 600],
    })
    pivot = monthly_category_pivot(orders)
    print(pivot)

    assert pivot['книги'].tolist() == [800, 1200]
    assert pivot['техника'].tolist() == [2500, 0]
    assert pivot['дом'].tolist() == [0, 600]
    assert pivot.sum(axis=1).tolist() == [3300, 1800]


# В октябре выручка выше, 3300 ₽ против 1800 ₽ в ноябре.
# Больше всего принесла техника (2500 ₽ из 5100 ₽), причем вся сумма пришлась на октябрь.
