# Задание 1. Склад: иерархия исключений и транзакции


class InventoryError(Exception):
    """Базовое исключение для модуля склада"""
    pass


class UnknownItemError(InventoryError, LookupError):
    """товара нет на складе
    
    Наследует LookupError, чтобы ловиться как KeyError/IndexError
    Это логично, т.к. это по сути ошибка поиска (ключ не найден)
    """
    
    def __init__(self, sku):
        self.sku = sku
        super().__init__(f'товар {sku!r} не найден на складе')


class InsufficientStockError(InventoryError):
    """товара не хватает
    
    Не наследует ValueError, т.к. это не ошибка значения параметра,
    а ошибка состояния (недостаточно товара в наличии)
    """
    
    def __init__(self, sku, requested, available):
        self.sku = sku
        self.requested = requested
        self.available = available
        super().__init__(
            f'товар {sku!r}: требуется {requested}, доступно {available}'
        )
    
    @property
    def shortage(self):
        """Недостаток товара (сколько не хватает)"""
        return self.requested - self.available


class InvalidQuantityError(InventoryError, ValueError):
    """количество некорректно (не целое, не положительное, или bool)
    
    Наследует ValueError, т.к. это ошибка значения параметра
    """
    
    def __init__(self, qty):
        super().__init__(
            f'количество должно быть целым положительным числом, получено {qty!r}'
        )


class Inventory:
    """учет остатков товаров на складе
    
    Поддерживает:
    - add(sku, qty) - добавить товар
    - remove(sku, qty) - списать товар
    - quantity(sku) - получить остаток
    - transaction() - контекст-менеджер для атомарных операций
    """
    
    def __init__(self):
        self._stock = {}  # {sku: qty}
        self._transaction_stack = []  # Стек снимков для вложенных транзакций
    
    def _validate_qty(self, qty):
        """валидация количества: целое положительное число, не bool
        
        Args:
            qty: проверяемое значение
        
        Raises:
            InvalidQuantityError: если значение некорректно
        """
        # проверка что это не bool (bool это подкласс int в Python!)
        if isinstance(qty, bool):
            raise InvalidQuantityError(qty)
        
        # проверка что это int и положительное
        if not isinstance(qty, int) or qty <= 0:
            raise InvalidQuantityError(qty)
    
    def add(self, sku, qty):
        """добавить товар на склад
        если товара не было, он появляется с количеством qty
        если товар уже был, количество увеличивается
        
        Args:
            sku: код товара
            qty: количество (должно быть целым положительным числом)
        
        Raises:
            InvalidQuantityError: если qty некорректно
        """
        self._validate_qty(qty)
        self._stock[sku] = self._stock.get(sku, 0) + qty
    
    def remove(self, sku, qty):
        """списать товар со склада
        
        Args:
            sku: код товара
            qty: количество для списания
        
        Raises:
            InvalidQuantityError: если qty некорректно
            UnknownItemError: если товара нет на складе
            InsufficientStockError: если товара не хватает
        """
        self._validate_qty(qty)
        
        if sku not in self._stock:
            raise UnknownItemError(sku) from None
        
        available = self._stock[sku]
        if qty > available:
            raise InsufficientStockError(sku, qty, available)
        
        self._stock[sku] -= qty
    
    def quantity(self, sku):
        """получить остаток товара на складе
        
        Args:
            sku: код товара
        
        Returns:
            int: остаток товара
        
        Raises:
            UnknownItemError: если товара нет на складе
        """
        if sku not in self._stock:
            raise UnknownItemError(sku) from None
        
        return self._stock[sku]
    
    def transaction(self):
        """контекст-менеджер для атомарных операций
        
        если внутри блока возникло ЛЮ БОе исключение (включая KeyboardInterrupt), все изменения внутри блока откатываются
        
        Поддерживает вложенные транзакции (пункт 1*):
        - Каждая транзакция сохраняет снимок состояния перед блоком
        - При откате восстанавливается последнее сохраненное состояние
        - Вложенные транзакции откатываются независимо
        
        Returns:
            _Transaction: контекст-менеджер
        """
        return _Transaction(self)


class _Transaction:
    """Внутренний класс для контекст-менеджера transaction()"""
    
    def __init__(self, inventory):
        self.inventory = inventory
        self.snapshot = None
    
    def __enter__(self):
        """Сохранить снимок состояния перед блоком"""
        self.snapshot = dict(self.inventory._stock)
        self.inventory._transaction_stack.append(self.snapshot)
        return self.inventory
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """откатить при исключении, иначе сохранить изменения
        
        Args:
            exc_type: тип исключения (или None если нет исключения)
            exc_val: значение исключения (или None)
            exc_tb: traceback исключения (или None)
        
        Returns:
            False: пробросить исключение дальше (если оно было)
        """
        # выгрузить из стека
        self.inventory._transaction_stack.pop()
        
        # если было ЛЮ БОе исключение - откатить
        if exc_type is not None:
            self.inventory._stock = dict(self.snapshot)
        
        # пробросить исключение дальше
        return False


if __name__ == '__main__':
    # базовые операции add/remove
    inv = Inventory()
    inv.add('apple', 10)
    inv.add('pear', 3)
    inv.add('apple', 5)
    assert inv.quantity('apple') == 15
    assert inv.quantity('pear') == 3
    
    # валидация количества
    for bad_qty in (0, -1, 2.5, '3', True):
        try:
            inv.add('banana', bad_qty)
            assert False, f'ожидали InvalidQuantityError для {bad_qty!r}'
        except InvalidQuantityError as e:
            assert isinstance(e, ValueError) and isinstance(e, InventoryError)
    
    # UnknownItemError
    try:
        inv.remove('kiwi', 1)
        assert False
    except UnknownItemError as e:
        assert e.sku == 'kiwi'
        assert isinstance(e, LookupError)
        assert isinstance(e, InventoryError)
        assert 'kiwi' in str(e)
        # проверяем что контекст подавлен (from None)
        assert e.__suppress_context__ or e.__context__ is None
    
    # InsufficientStockError
    try:
        inv.remove('pear', 5)
        assert False
    except InsufficientStockError as e:
        assert (e.sku, e.requested, e.available, e.shortage) == ('pear', 5, 3, 2)
    assert inv.quantity('pear') == 3  # остаток не изменился
    
    # успешная транзакция
    with inv.transaction():
        inv.remove('apple', 5)
        inv.add('kiwi', 7)
    assert inv.quantity('apple') == 10
    assert inv.quantity('kiwi') == 7
    
    # откат при исключении транзакции
    try:
        with inv.transaction():
            inv.remove('apple', 4)
            inv.add('plum', 2)
            inv.remove('pear', 100)  # Это выбросит исключение
        assert False
    except InsufficientStockError:
        pass
    assert inv.quantity('apple') == 10  # Вернулось
    assert inv.quantity('pear') == 3     # Вернулось
    try:
        inv.quantity('plum') # plum добавили внутри отмененной транзакции
        assert False, 'plum должна быть откачена'
    except UnknownItemError:
        pass
    
    # KeyboardInterrupt в транзакции
    try:
        with inv.transaction():
            inv.remove('apple', 1)
            raise KeyboardInterrupt
    except KeyboardInterrupt:
        pass
    assert inv.quantity('apple') == 10  # Откачено
    
    # опциональный пункт 1*: вложенные транзакции
    print("\n--- Пункт 1* (опциональный): вложенные транзакции ---")
    
    # вложенные транзакции (внутренняя упала)
    inv.add('orange', 10)
    
    with inv.transaction() as outer:
        inv.remove('orange', 1)
        try:
            with inv.transaction() as inner:
                inv.remove('orange', 2)
                inv.remove('pear', 100)  # Упадет
        except InsufficientStockError:
            pass
        
        # только внутренние изменения (-2) откачены, внешние (-1) остались
        assert inv.quantity('orange') == 9  # 10 - 1 (внешнее)
        assert inv.quantity('pear') == 3     # Не изменилось
    
    # вложенные транзакции (внешняя упала)
    try:
        with inv.transaction():
            inv.remove('orange', 1)
            with inv.transaction():
                inv.remove('orange', 1)
            raise RuntimeError('упали во внешней')
    except RuntimeError:
        pass
    
    # оба уровня откачены
    assert inv.quantity('orange') == 9

    print("\n  Все тесты passed!")


# 1.очему unknownitemerror наследует lookuperror
# unknownitemerror по сути это keyerror - ошибка поиска товара в словаре
# lookuperror - базовый класс для keyerror и indexerror
# наследование от lookuperror позволяет ловить ошибку и через 'except unknownitemerror'
# и через более общий 'except lookuperror', что полезно в высокоуровневом коде
# 
# insufficientstockerror не наследует lookuperror, т.к. это не ошибка поиска
# а ошибка состояния - товар найден, но количество недостаточно
