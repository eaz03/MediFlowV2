"""
Local development settings. Default for manage.py, wsgi.py and asgi.py.

Every value can still be overridden with an environment variable.
"""

import os

from .base import *  # noqa: F401,F403
from .base import env_bool, env_list

# Development-only fallback key. Never use it for a server that holds real data.
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-dev-only-key-do-not-use-in-production',
)

DEBUG = env_bool('DJANGO_DEBUG', default=True)

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1')
