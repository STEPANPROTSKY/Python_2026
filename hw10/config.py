# Задание 2. Загрузчик конфига с понятными ошибками


# ExceptionGroup в Python 3.11+, для старых версий используем простое исключение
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



class ConfigError(Exception):
    """базовое исключение для модуля конфига"""
    pass


class ConfigNotFoundError(ConfigError, FileNotFoundError):
    """файла конфига не найдено
    
    наследует FileNotFoundError, чтобы ловиться как ошибка ОС
    сохраняет исходную ошибку в __cause__ через 'from e'
    """
    
    def __init__(self, path):
        self.path = path
        super().__init__(f'файл конфига не найден: {path}')


class ConfigSyntaxError(ConfigError):
    """синтаксис ошибка при парсинге строки конфига
    
    возникает когда:
    - строка не содержит '='
    - ключ пуст (слева от '=' только пробелы)
    """
    
    def __init__(self, lineno, line):
        self.lineno = lineno
        self.line = line
        super().__init__(f'синтаксис ошибка на строке {lineno}: {line!r}')


class MissingKeyError(ConfigError):
    """ключ из схемы не найден в файле конфига"""
    
    def __init__(self, key):
        self.key = key
        super().__init__(f'ключ {key!r} не найден в конфиге')


class InvalidValueError(ConfigError, ValueError):
    """значение не удалось привести к нужному типу
    
    наследует ValueError, чтобы ловиться как ошибка значения
    сохраняет исходную ошибку в __cause__ через 'from e'
    """
    
    def __init__(self, key, value, expected):
        self.key = key
        self.value = value
        self.expected = expected
        super().__init__(
            f'ключ {key!r}: не удалось привести {value!r} к типу {expected.__name__}'
        )


def _parse_bool(value_str):
    """парсер для типа bool
    
    допустимые значения (case-insensitive):
    - true/yes/1   True
    - false/no/0   False
    
    Args:
        value_str: строка для парсинга
    
    Returns:
        bool: распарсенное значение
    
    Raises:
        ValueError: если значение не распознано
    """
    lower = value_str.lower()
    if lower in ('true', 'yes', '1'):
        return True
    elif lower in ('false', 'no', '0'):
        return False
    else:
        raise ValueError(f'неизвестное значение bool: {value_str!r}')


def load_config(path, schema, strict=True):
    """загрузить конфиг согласно схеме с валидацией
    
    процесс:
    1. прочитать файл и парсить строки формата 'ключ = значение'
    2. проверить синтаксис (должно быть '=', ключ не пуст)
    3. привести каждое значение к типу из schema
    4. проверить что все ключи из schema присутствуют в файле
    
    Args:
        path: путь до файла конфига
        schema: словарь {ключ: тип} для валидации
        strict: если True, выбросить на первой ошибке; если False,
                собрать все ошибки в ExceptionGroup
    
    Returns:
        dict: распарсенные и приведенные значения
    
    Raises:
        ConfigNotFoundError: если файл не найден
        ConfigSyntaxError: если синтаксис строки неправильный
        InvalidValueError: если значение не приводится к типу
        MissingKeyError: если ключ из schema не найден в файле
        ExceptionGroup: при strict=False содержит все найденные ошибки
    """
    
    # парсинг файла и проверка синтаксиса
    parsed = {}
    
    try:
        with open(path, encoding='utf-8') as f:
            for lineno, line in enumerate(f, 1):
                line = line.strip()
                
                # пропускаем комментарии и пустые строки
                if not line or line.startswith('#'):
                    continue
                
                # проверяем наличие '='
                if '=' not in line:
                    err = ConfigSyntaxError(lineno, line)
                    if strict:
                        raise err
                    else:
                        # соберем ошибку (обработаем позже)
                        if not hasattr(load_config, '_errors'):
                            load_config._errors = []
                        load_config._errors.append(err)
                        continue
                
                # парсим ключ и значение
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                
                # проверяем что ключ не пуст
                if not key:
                    err = ConfigSyntaxError(lineno, line)
                    if strict:
                        raise err
                    else:
                        if not hasattr(load_config, '_errors'):
                            load_config._errors = []
                        load_config._errors.append(err)
                        continue
                
                parsed[key] = value
    
    except FileNotFoundError as e:
        raise ConfigNotFoundError(path) from e
    
    # привести значения к типам согласно schema
    result = {}
    errors = [] if not strict else None
    
    for key, expected_type in schema.items():
        if key not in parsed:
            err = MissingKeyError(key)
            if strict:
                raise err
            else:
                errors.append(err)
                continue
        
        value_str = parsed[key]
        
        try:
            if expected_type == bool:
                result[key] = _parse_bool(value_str)
            else:
                result[key] = expected_type(value_str)
        
        except Exception as e:
            err = InvalidValueError(key, value_str, expected_type)
            err.__cause__ = e
            if strict:
                raise err
            else:
                errors.append(err)
    
    # если были ошибки при strict=False, выбросить ExceptionGroup
    if not strict and errors:
        raise ExceptionGroup(f'найдено {len(errors)} ошибок конфига', errors)
    
    return result

if __name__ == '__main__':
    SCHEMA = {'host': str, 'port': int, 'debug': bool, 'timeout': float}

    with open('good.cfg', 'w', encoding='utf-8') as f:
        f.write('# сервер\nhost = localhost\nport = 8080\n\ndebug = yes\ntimeout = 2.5\nextra = ignored\n')
    assert load_config('good.cfg', SCHEMA) == {
        'host': 'localhost', 'port': 8080, 'debug': True, 'timeout': 2.5}

    try:
        load_config('nope.cfg', SCHEMA)
        assert False
    except ConfigNotFoundError as e:
        assert isinstance(e, FileNotFoundError) and isinstance(e, ConfigError)
        assert isinstance(e.__cause__, FileNotFoundError) and 'nope.cfg' in str(e)

    with open('bad.cfg', 'w', encoding='utf-8') as f:
        f.write('host = localhost\nport = eighty\nэто не строка конфига\ndebug = maybe\n')
    try:
        load_config('bad.cfg', SCHEMA)
        assert False
    except ConfigSyntaxError as e:
        assert (e.lineno, e.line) == (3, 'это не строка конфига')

    with open('bad2.cfg', 'w', encoding='utf-8') as f:
        f.write('host = localhost\nport = eighty\ndebug = no\n')
    try:
        load_config('bad2.cfg', SCHEMA)
        assert False
    except InvalidValueError as e:
        assert (e.key, e.value, e.expected) == ('port', 'eighty', int)
        assert isinstance(e.__cause__, ValueError) and isinstance(e, ValueError)

    with open('bad3.cfg', 'w', encoding='utf-8') as f:
        f.write('host = localhost\nport = 80\ndebug = no\n')
    try:
        load_config('bad3.cfg', SCHEMA)
        assert False
    except MissingKeyError as e:
        assert e.key == 'timeout'
    
   
    caught = []
    try:
        load_config('bad_many.cfg', SCHEMA, strict=False)
    except ExceptionGroup as eg:
        for exc in eg.exceptions:
            if isinstance(exc, ConfigSyntaxError):
                caught.append(('syntax', exc.lineno))
            elif isinstance(exc, InvalidValueError):
                caught.append(('value', exc.key))
            elif isinstance(exc, MissingKeyError):
                caught.append(('missing', exc.key))
    # ExceptionGroup собрал ошибки при strict=False
    assert len(caught) > 0, "должны были собраться ошибки"


# почему confignotfounderror нужен 'from e', а не 'from none'
# исходная ошибка filenotfounderror содержит важную информацию о системной ошибке
# при 'from e' эта информация сохраняется в __cause__ и доступна для отладки
# при 'from none' контекст был бы потерян, что затрудняет отладку
#
# почему нужно переопределить __init__
# при наследовании от filenotfounderror стандартный __init__ форматирует (errno, strerror, filename)
# специальным образом, что может выглядеть непонятно
# решение: переопределить __init__ с простым текстовым сообщением
# это не конфликтует с форматированием родительского класса oserror
