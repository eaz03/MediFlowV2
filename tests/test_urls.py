"""URL conventions (R8): namespaces, trailing slashes, kebab-case, records by primary key."""

import re

from django.test import SimpleTestCase
from django.urls import URLPattern, get_resolver

APPS = {'accounts', 'clinic', 'exams', 'dashboard'}


class UrlConventionsTest(SimpleTestCase):
    """New routes must follow the same rules as the existing ones."""

    def app_patterns(self) -> list[tuple[str, URLPattern]]:
        return [
            (resolver.app_name, pattern)
            for resolver in get_resolver().url_patterns if getattr(resolver, 'app_name', None) in APPS
            for pattern in resolver.url_patterns
        ]

    def test_every_app_has_its_namespace(self) -> None:
        self.assertEqual({app for app, _ in self.app_patterns()}, APPS)

    def test_routes_follow_the_conventions(self) -> None:
        segment = r'([a-z0-9]+(-[a-z0-9]+)*|<int:pk>)/'
        for app, pattern in self.app_patterns():
            route = str(pattern.pattern)
            with self.subTest(app=app, route=route):
                self.assertRegex(route, re.compile(rf'^({segment})*$'))
