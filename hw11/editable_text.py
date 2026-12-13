"""Задания 2 и 3*. Блокировка редактирования и вложенные блокировки"""

from contextlib import contextmanager


class EditableText:
    def __init__(self, text):
        self.text = text
        self._lock_depth = 0

    def replace(self, old, new):
        if self._lock_depth > 0:
            raise RuntimeError('документ заблокирован')
        self.text = self.text.replace(old, new)

    @contextmanager
    def locked(self):
        self._lock_depth += 1
        try:
            yield self
        finally:
            # вышли из одного with, но снаружи может быть еще один
            self._lock_depth -= 1


if __name__ == '__main__':
    doc = EditableText('кот и котенок')
    doc.replace('кот', 'пёс')
    assert doc.text == 'пёс и пёсенок'

    try:
        with doc.locked() as current:
            assert current is doc
            doc.replace('пёс', 'кот')
        assert False, 'ожидали RuntimeError'
    except RuntimeError as e:
        assert str(e) == 'документ заблокирован'

    assert doc.text == 'пёс и пёсенок'
    doc.replace('пёс', 'кот')
    assert doc.text == 'кот и котенок'

    try:
        with doc.locked():
            raise ValueError('ошибка в другом коде')
    except ValueError:
        pass
    doc.replace('котенок', 'щенок')
    assert doc.text == 'кот и щенок'

    print('задание 2: OK')

    # задание 3*
    with doc.locked():
        with doc.locked() as current:
            assert current is doc
        try:
            doc.replace('кот', 'пёс')
            assert False, 'внешняя блокировка еще действует'
        except RuntimeError as e:
            assert str(e) == 'документ заблокирован'

    assert doc.text == 'кот и щенок'
    doc.replace('кот', 'пёс')
    assert doc.text == 'пёс и щенок'
    print('задание 3*: OK')
