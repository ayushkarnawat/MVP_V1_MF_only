"""Built-in journal event registration."""
from app.services.events.generators import GENERATORS, REAL_IMPORT_KINDS, facts_text
from app.services.events.registry import register_generator

for _kind, _generator in GENERATORS.items():
    register_generator(_kind, _generator)
