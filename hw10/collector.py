# Задание 4*. Сборщик ошибок для пакетной обработки


try:
    ExceptionGroup
except NameError:
    # fallback для Python < 3.11
    class ExceptionGroup(Exception):
        """простой fallback для собирания нескольких исключений"""
        def __init__(self, message, exceptions):
            self.message = message
            self.exceptions = exceptions
            super().__init__(f'{message}: {len(exceptions)} ошибок')


class ErrorCollector:
    """сборщик ошибок для пакетной обработки
    Собирает исключения указанных типов, добавляет информацию о контексте,
    и позволяет выбросить их все сразу в виде ExceptionGroup
        """
    
    def __init__(self, *exc_types):
        """создать сборщик
        Args:
            exc_types: типы исключений для перехвата (по умолчанию Exception)
        """
        self.exc_types = exc_types if exc_types else (Exception,)
        self.errors = []  # [(item, exc), ...]
    
    def catch(self, item):
        """контекст-менеджер для перехвата ошибок при обработке item
        
        Args:
            item: объект, который обрабатывается
        
        Returns:
            _Catch: контекст-менеджер
        """
        return _Catch(self, item)
    
    def __bool__(self):
        """проверка: были ли ошибки?
        
        Returns:
            bool: True если есть ошибки, False если нет
        """
        return len(self.errors) > 0
    
    def raise_if_any(self, message=None):
        """выбросить ExceptionGroup со всеми ошибками или ничего
        
        Args:
            message: текст сообщения (если None, используется стандартный)
        
        Raises:
            ExceptionGroup: если есть ошибки
        """
        if not self.errors:
            return
        
        exceptions = [exc for _, exc in self.errors]
        raise ExceptionGroup(
            message or f'собрано {len(exceptions)} ошибок при обработке',
            exceptions
        )


class _Catch:
    """внутренний контекст-менеджер для catch()"""
    
    def __init__(self, collector, item):
        self.collector = collector
        self.item = item
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """перехватить или пробросить исключение
        
        Args:
            exc_type: тип исключения (или None)
            exc_val: значение исключения (или None)
            exc_tb: traceback исключения (или None)
        
        Returns:
            bool: True если исключение перехвачено и подавлено,
                  False если исключение нужно пробросить дальше
        """
        if exc_type is None:
            # нет исключения
            return False
        
        # проверить, относится ли исключение к отслеживаемым типам
        if exc_type and issubclass(exc_type, self.collector.exc_types):
            # это наша ошибка - перехватить и собрать
            # add_note() в Python 3.11+, для старых версий используем __notes__
            note_text = f'при обработке {self.item!r}'
            if hasattr(exc_val, 'add_note'):
                exc_val.add_note(note_text)
            else:
                # fallback для Python < 3.11
                if not hasattr(exc_val, '__notes__'):
                    exc_val.__notes__ = []
                exc_val.__notes__.append(note_text)
            
            self.collector.errors.append((self.item, exc_val))
            return True  # подавить исключение (не пробросить)
        
        # это не наша ошибка - пробросить дальше
        return False


if __name__ == '__main__':
    # функция для тестирования
    def process(x):
        if x < 0:
            raise ValueError(f'отрицательное число {x}')
        if x == 0:
            raise ZeroDivisionError('деление на ноль')
        return 10 / x
    
    # базовая функциональность
    collector = ErrorCollector(ValueError, ZeroDivisionError)
    results = []
    
    for x in [5, -1, 2, 0, -7]:
        with collector.catch(x):
            results.append(process(x))
    
    assert results == [2.0, 5.0], f"результаты: {results}"
    assert bool(collector) == True, "должны быть ошибки"
    assert [item for item, _ in collector.errors] == [-1, 0, -7], \
        f"ошибочные элементы: {[item for item, _ in collector.errors]}"
    print(f"    обработано: {results}")
    print(f"    ошибки: {[item for item, _ in collector.errors]}")
    
    # заметка добавлена
    assert collector.errors[0][1].__notes__ == ['при обработке -1']
    print(f"первая ошибка: {collector.errors[0][1].__notes__}")
    
    # другие типы исключений пролетают
    collector2 = ErrorCollector(ValueError)
    
    try:
        with collector2.catch('x'):
            raise TypeError('не наш тип')
        assert False, 'ожидали TypeError'
    except TypeError as e:
        assert str(e) == 'не наш тип'
    print("TypeError пробросился дальше")
    
    # raise_if_any с ExceptionGroup
    got = {}
    try:
        collector.raise_if_any()
    except ExceptionGroup as eg:
        # попробуем обработать как настоящий ExceptionGroup (Python 3.11+)
        # или как fallback
        for exc in eg.exceptions:
            if isinstance(exc, ValueError):
                got['value'] = got.get('value', 0) + 1
            elif isinstance(exc, ZeroDivisionError):
                got['zero'] = got.get('zero', 0) + 1
    
    assert got == {'value': 2, 'zero': 1}, f"распределение ошибок: {got}"
    print(f"ExceptionGroup: {got}")
    
    # raise_if_any когда ошибок нет
    collector3 = ErrorCollector()
    collector3.raise_if_any()  # должно ничего не делать
    
    # bool(collector) для проверки
    collector4 = ErrorCollector(ValueError)
    
    with collector4.catch(1):
        pass  # нет ошибки
    
    assert bool(collector4) == False
    print("bool(collector) = False без ошибок")
    
    # кастомный message для raise_if_any
    collector5 = ErrorCollector(ValueError)
    
    try:
        with collector5.catch('item'):
            raise ValueError('плохо')
        collector5.raise_if_any('Критические ошибки')
    except ExceptionGroup as eg:
        assert 'Критические ошибки' in eg.message
    print("кастомное сообщение работает")
    
    # обработка разных типов ошибок
    def risky_process(x):
        if x < 0:
            raise ValueError('отрицательное')
        if x == 0:
            raise KeyError('ноль')
        if x == 1:
            raise TypeError('один')
        return x * 2
    
    collector6 = ErrorCollector(ValueError, KeyError)  # TypeError пролетит
    results = []
    unhandled = []
    
    for x in [-1, 0, 1, 2]:
        try:
            with collector6.catch(x):
                results.append(risky_process(x))
        except TypeError:
            # TypeError не в списке - пролетел
            unhandled.append(x)
    
    assert results == [4]  # Только успешно обработанный 2
    assert len(collector6.errors) == 2  # ValueError (-1) и KeyError (0)
    assert unhandled == [1]  # TypeError пролетел
    print(f"результаты: {results}")
    print(f"собрано ошибок: {len(collector6.errors)}")
    print(f"непрограммируемые ошибки: {unhandled}")
    
    # вложенные with collector.catch()
    collector7 = ErrorCollector(ValueError)
    
    for outer in [1, 2, 3]:
        with collector7.catch(('outer', outer)):
            for inner in [10, 20]:
                with collector7.catch(('inner', inner)):
                    if outer == 2 and inner == 20:
                        raise ValueError('упали')
    
    assert len(collector7.errors) == 1
    assert collector7.errors[0][0] == ('inner', 20)
    print(f"вложенная обработка: {collector7.errors[0][0]}")


# читаем файл продаж с ErrorCollector вместо списка ошибок
# это позволяет собрать все ошибки и выбросить ExceptionGroup
def read_sales_with_collector(path):
    """читает CSV файл продаж и собирает ошибки через ErrorCollector"""
    collector = ErrorCollector(ValueError, TypeError)
    
    with open(path, encoding='utf-8') as f:
        for lineno, line in enumerate(f, 1):
            with collector.catch(('line', lineno)):
                line = line.rstrip('\n')
                if not line or line.startswith('#'):
                    continue
                
                fields = line.split(',')
                if len(fields) != 5:
                    raise ValueError(f'ожидается 5 полей, получено {len(fields)}')
                
                date, category, product, qty_str, price_str = fields
                qty = int(qty_str)
                price = float(price_str)
                
                yield {'date': date, 'category': category, 'product': product, 'qty': qty, 'price': price}
    
    collector.raise_if_any()

# сравнение подходов:
# hw6/sales.py: errors = [], собираем (lineno, line) в список, проверяем после обработки
# hw10 с collector: ErrorCollector собирает исключения, выбрасывает ExceptionGroup
# плюсы collector: контекст добавляется к каждому исключению через add_note()
# плюсы старого подхода: проще, не требует создавать специальный класс
