"""
Server settings. Select with DJANGO_SETTINGS_MODULE=mediflow.settings.prod.

Required environment variables:
- DJANGO_SECRET_KEY: a long random value, unique per server
- DJANGO_ALLOWED_HOSTS: comma-separated host names or IPs the site is served on
"""

import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403
from .base import env_bool, env_list

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    raise ImproperlyConfigured('DJANGO_SECRET_KEY must be set in production.')

DEBUG = False

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS')
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured('DJANGO_ALLOWED_HOSTS must be set in production.')

# Send login/CSRF cookies only over HTTPS. Set DJANGO_SECURE_COOKIES=false only
# for a server without HTTPS (e.g. a bare IP), otherwise login won't work there.
SESSION_COOKIE_SECURE = env_bool('DJANGO_SECURE_COOKIES', default=True)
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
