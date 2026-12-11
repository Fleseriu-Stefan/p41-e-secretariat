from fastapi import FastAPI
from sqlalchemy import Engine

from app.settings import AppSettings


def create_app(settings: AppSettings | None = None, engine: Engine | None = None):
    return FastAPI()
