"""Задание 2. Отчет по городам"""

import pandas as pd


def city_report(orders, targets):
    paid = orders.query("status == 'оплачен'")
    report = (paid.groupby('city', as_index=False)
                  .agg(orders=('order_id', 'nunique'),
                       customers=('customer_id', 'nunique'),
                       revenue=('revenue', 'sum'),
                       average_check=('revenue', 'mean')))

    # после группировки на каждый город приходится одна строка, в плане тоже
    report = report.merge(targets, on='city', how='left', validate='one_to_one')
    report['target_gap'] = report['revenue'] - report['target']
    return report.sort_values('revenue', ascending=False)


if __name__ == '__main__':
    orders = pd.DataFrame({
        'order_id': [1, 2, 3, 4],
        'city': ['Москва', 'Москва', 'Казань', 'Санкт-Петербург'],
        'customer_id': [10, 11, 10, 12],
        'status': ['оплачен', 'оплачен', 'оплачен', 'отменен'],
        'revenue': [1500, 500, 700, 900],
    })
    targets = pd.DataFrame({
        'city': ['Москва', 'Санкт-Петербург', 'Казань'],
        'manager': ['Алина', 'Борис', 'Вера'],
        'target': [1800, 1000, 800],
    })
    report = city_report(orders, targets)

    assert report['city'].tolist() == ['Москва', 'Казань']
    moscow = report.loc[report['city'] == 'Москва'].iloc[0]
    assert (moscow['orders'], moscow['customers'], moscow['revenue']) == (2, 2, 2000)
    assert moscow['manager'] == 'Алина' and moscow['target_gap'] == 200

    # свои проверки
    assert moscow['average_check'] == 1000
    assert report['target_gap'].tolist() == [200, -100]

    # один покупатель сделал два заказа
    orders.loc[1, 'customer_id'] = 10
    source = orders.copy(deep=True)
    plan = targets.copy(deep=True)
    report = city_report(orders, targets)
    assert report['customers'].tolist() == [1, 1]
    assert orders.equals(source) and targets.equals(plan)
    print('city_report: все проверки пройдены')
