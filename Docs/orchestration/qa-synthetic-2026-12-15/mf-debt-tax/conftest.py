import os, sys, importlib.util
from pathlib import Path
B = os.environ["QA_BACKEND"]
sys.path.insert(0, B); sys.path.insert(0, B + "/tests")
spec = importlib.util.spec_from_file_location("backend_conftest", B + "/tests/conftest.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
globals().update({k: v for k, v in vars(m).items() if not k.startswith("__")})
