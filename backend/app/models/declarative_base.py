"""Declarative base for all ORM models.

Defined here (separate from database.py) so that alembic/env.py can import
Base without triggering async engine creation.
"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
