import os
import sys

# Set env vars before any app module is imported so Celery and SQLAlchemy
# don't try to connect to real services during tests.
os.environ.setdefault('REDIS_URL', 'redis://localhost:6379/0')
os.environ.setdefault('DATABASE_URL', 'sqlite:///:memory:')

# Make the app directory importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest


@pytest.fixture
def client():
    from app import app
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c
