"""Specialist departments (M9).

Each department is a sub-package `app/depts/<department_id>/` with a `router.py`
exposing `router` (an APIRouter under `/api/d/<department_id>`). Routers are
discovered automatically and mounted behind login in `app/main.py`.
See docs/DEPARTMENT_KIT.md.
"""

import importlib
import pkgutil
from pathlib import Path

from fastapi import APIRouter


def discover() -> list[tuple[str, APIRouter]]:
    """(department_id, router) for every department package with a router module."""
    found = []
    for info in sorted(pkgutil.iter_modules([str(Path(__file__).parent)]), key=lambda i: i.name):
        if not info.ispkg or info.name.startswith("_"):
            continue
        try:
            module = importlib.import_module(f"app.depts.{info.name}.router")
        except ModuleNotFoundError as error:
            if error.name == f"app.depts.{info.name}.router":
                continue  # package without a router yet
            raise
        found.append((info.name, module.router))
    return found
