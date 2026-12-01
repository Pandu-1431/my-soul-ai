"""Vercel entry point: the FastAPI app is served as a Python function (docs/deploy.md)."""

from app.main import app

__all__ = ["app"]
