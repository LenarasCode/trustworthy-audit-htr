"""WSGI entry point for Gunicorn: gunicorn trustlog.wsgi:app"""
from .config import Config
from .web import create_app

app = create_app(Config())
