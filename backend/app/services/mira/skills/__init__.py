from importlib import import_module
from pkgutil import iter_modules


def load_skills():
    for module in sorted(iter_modules(__path__), key=lambda item: item.name):
        if module.name != 'base':
            import_module(f'{__name__}.{module.name}')
