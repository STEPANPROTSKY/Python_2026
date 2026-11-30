# Задание 3. Временная подмена атрибутов


class TemporaryAttrs:
    """контекст-менеджер для временной подмены атрибутов
    
    наглядный вариант реализации через класс с __enter__/__exit__
    """
    
    def __init__(self, obj, **changes):
        """создать контекст-менеджер
        
        Args:
            obj: объект, у которого меняются атрибуты
            changes: словарь {имя_атрибута: новое_значение}
        """
        self.obj = obj
        self.changes = changes
        self.saved = {}  # {имя: (источник, значение)}
    
    def __enter__(self):
        """сохранить исходное состояние и установить новые значения
        
        Для каждого меняемого атрибута:
        1. Проверяем: есть ли он в __dict__ экземпляра
        2. если нет: есть ли он в классе (или parents)
        3. если нет: атрибута нет вообще
        
        Сохраняем информацию о источнике
        """
        # сохранить исходное состояние для каждого атрибута
        for name in self.changes:
            # получить __dict__ экземпляра (если существует)
            obj_dict = vars(self.obj) if hasattr(self.obj, '__dict__') else {}
            
            if name in obj_dict:
                # атрибут есть в экземпляре
                self.saved[name] = ('instance', obj_dict[name])
            elif hasattr(type(self.obj), name):
                # атрибут есть в классе (не в экземпляре)
                self.saved[name] = ('class', getattr(type(self.obj), name))
            else:
                # атрибута нет вообще
                self.saved[name] = ('none', None)
        
        # установить новые значения
        try:
            for name, value in self.changes.items():
                setattr(self.obj, name, value)
        except AttributeError:
            # если установка упала (напр., __slots__ или read-only property),
            # откатить уже установленные атрибуты и пробросить исключение
            for set_name in list(self.changes.keys()):
                if set_name in vars(self.obj):
                    delattr(self.obj, set_name)
            raise
        
        return self.obj
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """восстановить исходное состояние
        
        Args:
            exc_type: тип исключения (или None)
            exc_val: значение исключения (или None)
            exc_tb: traceback исключения (или None)
        
        Returns:
            False: пробросить исключение дальше (если оно было)
        """
        # восстановить каждый атрибут
        for name, (source, value) in self.saved.items():
            if source == 'instance':
                # был в экземпляре   восстановить
                setattr(self.obj, name, value)
            elif source == 'class':
                # был в классе   удалить из экземпляра, чтоб снова браться из класса
                if hasattr(self.obj, '__dict__'):
                    vars(self.obj).pop(name, None)
            else:  # source == 'none'
                # не было вообще   удалить из экземпляра
                if hasattr(self.obj, '__dict__'):
                    vars(self.obj).pop(name, None)
        
        # пробросить исключение дальше (если оно было)
        return False

if __name__ == '__main__':
    # класс для тестирования
    class Settings:
        debug = False

        def __init__(self):
            self.timeout = 10

    s = Settings()
    with temporary_attrs(s, timeout=1, debug=True, region='eu') as obj:
        assert obj is s and (s.timeout, s.debug, s.region) == (1, True, 'eu')
    assert s.timeout == 10 and s.debug is False and not hasattr(s, 'region')
    assert 'debug' not in vars(s)

    try:
        with temporary_attrs(s, timeout=0):
            raise RuntimeError('упали')
    except RuntimeError:
        pass
    assert s.timeout == 10

    class Slotted:
        __slots__ = ('a',)
        def __init__(self):
            self.a = 1

    sl = Slotted()
    try:
        with temporary_attrs(sl, a=2, b=3):
            assert False, 'тело не должно выполниться'
    except AttributeError:
        pass
    assert sl.a == 1

    import math
    with temporary_attrs(math, pi=3):
        assert math.pi == 3
    assert math.pi != 3

    print('все тесты passed')


# почему обязателен try/finally
# в python объект имеет два слоя атрибутов: __dict__ экземпляра и классовые атрибуты
# при доступе python сначала ищет в __dict__, потом в классе
# временная подмена должна восстановить исходное состояние в любом случае
# даже если ввнутри блока возникло исключение, иначе документ останется в измененном состоянии
# finally гарантирует выполнение кода восстановления при любом выходе из блока
