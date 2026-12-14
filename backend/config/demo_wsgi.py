"""Dedicated PythonAnywhere entry point. Never fall back to the regular database."""

import os

os.environ["NEXT_PAY_PYTHONANYWHERE"] = "1"
os.environ["DEMO_MODE"] = "1"
os.environ["DJANGO_DEBUG"] = "0"

from .wsgi import application  # noqa: E402, F401
