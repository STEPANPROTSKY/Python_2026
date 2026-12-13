"""Задание 1. Временная подмена атрибутов"""

from contextlib import contextmanager


def _has_own_attr(obj, name):
    if hasattr(obj, '__dict__') and name in vars(obj):
        return True
    # слот может быть объявлен у родителя и пока не иметь значения
    for cls in type(obj).__mro__:
        slots = vars(cls).get('__slots__', ())
        if isinstance(slots, str):
            slots = (slots,)
        if name in slots:
            return hasattr(obj, name)
    return False


@contextmanager
def temporary_attrs(obj, **changes):
    saved = []
    try:
        for name, value in changes.items():
            existed = _has_own_attr(obj, name)
            old = getattr(obj, name) if existed else None
            setattr(obj, name, value)
            # запоминаем только то, что получилось поменять
            saved.append((name, existed, old))
        yield obj
    finally:
        for name, existed, old in reversed(saved):
            if existed:
                setattr(obj, name, old)
            elif _has_own_attr(obj, name):
                delattr(obj, name)


if __name__ == '__main__':
    class Settings:
        debug = False

        def __init__(self):
            self.timeout = 10

    s = Settings()
    with temporary_attrs(s, timeout=1, debug=True, region='eu') as current:
        assert current is s
        assert (s.timeout, s.debug, s.region) == (1, True, 'eu')

    assert s.timeout == 10
    assert s.debug is False
    assert not hasattr(s, 'region')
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

    print('задание 1: OK')

    # свои проверки
    s.region = None
    with temporary_attrs(s, region='eu'):
        with temporary_attrs(s, region='us'):
            assert s.region == 'us'
        assert s.region == 'eu'
    assert s.region is None

    class Child(Slotted):
        __slots__ = ('b',)

    child = Child()
    with temporary_attrs(child, a=2, b=3):
        assert (child.a, child.b) == (2, 3)
    assert child.a == 1 and not hasattr(child, 'b')


# getattr(s, 'debug') вернет False, хотя debug лежит в Settings.
# Если записать False обратно через setattr, у s появится свой debug и
# изменения Settings.debug на него больше не повлияют. Поэтому временный
# атрибут экземпляра после выхода из with удаляем.
