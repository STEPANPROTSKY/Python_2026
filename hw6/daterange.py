# Задание 2. Свой диапазон дат

from datetime import date, timedelta


class DateRange:
    """диапазон дат от start включительно до stop исключительно
    Args:
        start: дата начала (включительно)
        stop: дата конца (исключительно)
        step: шаг в днях (по умолчанию 1)

    Raises:
        ValueError: если step <= 0
    """
    
    def __init__(self, start: date, stop: date, step: int = 1):
        if step <= 0:
            raise ValueError(f'step должен быть положительным, получено {step}')
        self.start = start
        self.stop = stop
        self.step = step
    
    def __iter__(self):
        """генератор дат в диапазоне"""
        current = self.start
        while current < self.stop:
            yield current
            current += timedelta(days=self.step)
    
    def __len__(self):
        """количество дат в диапазоне за O(1)
        
        Формула: ceil((stop - start) / step)
        где ceil целые деление можно сделать как (a + b - 1) // b
        """
        delta_days = (self.stop - self.start).days
        if delta_days <= 0:
            return 0
        return (delta_days + self.step - 1) // self.step
    
    def __getitem__(self, index):
        """индексация и слайсинг
        Args:
            index: целое число (может быть отрицательным) или slice
        
        Returns:
            date или DateRange (если слайс)
        
        Raises:
            IndexError: если индекс вне диапазона
        """
        if isinstance(index, slice):
            # поддержка слайсов
            # r[1:3] возвращает новый DateRange с элементами 1 и 2
            # r[::2] возвращает новый DateRange с увеличенным шагом
            
            start_idx = index.start if index.start is not None else 0
            stop_idx = index.stop if index.stop is not None else len(self)
            slice_step = index.step if index.step is not None else 1
            
            # нормализуем отрицательные индексы
            if start_idx < 0:
                start_idx = max(0, len(self) + start_idx)
            if stop_idx < 0:
                stop_idx = max(0, len(self) + stop_idx)
            
            # ограничиваем индексы границами диапазона
            start_idx = max(0, min(start_idx, len(self)))
            stop_idx = max(0, min(stop_idx, len(self)))
            
            if start_idx >= stop_idx or slice_step <= 0:
                # возвращаем пустой диапазон
                return DateRange(self.start, self.start, self.step)
            
            new_start = self.start + timedelta(days=start_idx * self.step)
            new_stop = self.start + timedelta(days=stop_idx * self.step)
            new_step = self.step * slice_step
            
            return DateRange(new_start, new_stop, new_step)
        
        else:
            # обрабатываем обычную индексацию
            # нормализуем отрицательные индексы
            if index < 0:
                index = len(self) + index
            
            # проверяем границы
            if index < 0 or index >= len(self):
                raise IndexError(f'индекс {index} вне диапазона [0, {len(self)})')
            
            return self.start + timedelta(days=index * self.step)
    
    def __contains__(self, d: date) -> bool:
        """проверка d in r за O(1) без перебора
        
        d в диапазоне если: d >= start, d < stop, (d - start) кратно step
        """
        if d < self.start or d >= self.stop:
            return False
        
        delta_days = (d - self.start).days
        return delta_days % self.step == 0
    
    def __reversed__(self):
        """генератор дат в обратном порядке без создания списка"""
        # находим последнюю дату
        delta_days = (self.stop - self.start).days
        last_offset = (delta_days - 1) if delta_days > 0 else 0
        last_offset = (last_offset // self.step) * self.step
        
        current = self.start + timedelta(days=last_offset)
        
        while current >= self.start:
            yield current
            current -= timedelta(days=self.step)
    
    def __repr__(self):
        """Строковое представление для интерактивного режима"""
        return f'DateRange({self.start!r}, {self.stop!r}, {self.step})'
    
    def __eq__(self, other):
        """Сравнение двух DateRange"""
        if not isinstance(other, DateRange):
            return NotImplemented
        return (self.start, self.stop, self.step) == (other.start, other.stop, other.step)


if __name__ == '__main__':
    from datetime import date

    r = DateRange(date(2026, 10, 1), date(2026, 10, 11), 3)
    assert list(r) == [date(2026, 10, 1), date(2026, 10, 4), date(2026, 10, 7), date(2026, 10, 10)]
    assert list(r) == list(r)
    assert sum(1 for a in r for b in r) == 16
    assert len(r) == 4
    assert len(DateRange(date(2026, 1, 1), date(2026, 1, 1))) == 0
    assert len(DateRange(date(2026, 1, 5), date(2026, 1, 1))) == 0
    assert r[0] == date(2026, 10, 1) and r[-1] == date(2026, 10, 10)
    try:
        r[4]
        assert False, 'ожидали IndexError'
    except IndexError:
        pass
    assert date(2026, 10, 7) in r
    assert date(2026, 10, 8) not in r and date(2026, 10, 13) not in r
    assert list(reversed(r))[0] == date(2026, 10, 10)
    assert repr(r) == 'DateRange(datetime.date(2026, 10, 1), datetime.date(2026, 10, 11), 3)'
    assert DateRange(date(2026, 1, 1), date(2026, 1, 3)) == DateRange(date(2026, 1, 1), date(2026, 1, 3))
    big = DateRange(date(1, 1, 1), date(9999, 12, 31))
    assert date(2026, 10, 17) in big and len(big) == 3652058

    # тест срезов (пункт 2*)
    s = r[1:3]
    assert isinstance(s, DateRange) and list(s) == [date(2026, 10, 4), date(2026, 10, 7)]
    assert list(r[::2]) == [date(2026, 10, 1), date(2026, 10, 7)]

    # тест ValueError для step <= 0
    try:
        DateRange(date(2026, 1, 1), date(2026, 1, 10), 0)
        assert False, 'ожидали ValueError'
    except ValueError:
        pass

    print('все тесты passed')


# __iter__ возвращает новый генератор для каждого обхода, а не self
# если бы возвращали self, вложенные циклы не работали бы правильно:
# - внешний цикл исчерпал бы итератор полностью
# - внутренний цикл получил бы пустой исчерпанный итератор
# в результате внутренний цикл не выполнился бы совсем
# решение: __iter__ создает новый генератор каждый раз, так что оба цикла
# работают независимо с собственными итераторами (протокол итерации из лекции 6)
