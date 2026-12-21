import subprocess
import sys


def run_fresh(code):
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_notification_models_register_in_fresh_process():
    run_fresh("import app.models; from app.db.base import Base; assert {'app_settings','notification_deliveries','source_checks'} <= Base.metadata.tables.keys()")


def test_main_includes_notification_router():
    # Keep module initialization isolated from the other API test clients.
    run_fresh('''
from fastapi import FastAPI
original = FastAPI.include_router
included = []
def include(self, router, *args, **kwargs):
    included.append(router)
    return original(self, router, *args, **kwargs)
FastAPI.include_router = include
from app import main
from app.api import notifications
assert notifications.router in included
''')
