"""Custom middleware."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from django.conf import settings
from django.http import HttpResponse
from django.middleware import cache, common
from django.utils.cache import has_vary_header

if TYPE_CHECKING:  # pragma: no cover
    from django.http import HttpRequest


class HttpResponseTooEarly(HttpResponse):
    status_code = 425


class BaseMiddleware(common.CommonMiddleware):
    """``CommonMiddleware`` with custom patches."""

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """
        Patched to allow :const:`blocked user agents
        <MangAdventure.settings.DISALLOWED_USER_AGENTS>`
        to view ``/robots.txt``.

        It also sends a :status:`425` response if
        the :header:`Early-Data` header has been set.

        :param request: The original request.

        :return: The response to the request.
        """
        if request.path == '/robots.txt':
            return cast(HttpResponse, self.get_response(request))
        if request.method != 'GET' and \
                request.META.get('HTTP_EARLY_DATA') == '1':
            return HttpResponseTooEarly()
        return cast(HttpResponse, super().__call__(request))


class UpdateCacheMiddleware(cache.UpdateCacheMiddleware):
    """``UpdateCacheMiddleware`` that doesn't cache user pages."""

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """
        Mark session-dependent responses as private and update the cache.

        :param request: The original request.

        :return: The response to the request.
        """
        response = cast(HttpResponse, self.get_response(request))
        if settings.SESSION_COOKIE_NAME in request.COOKIES and \
                has_vary_header(response, 'Cookie'):
            if 'no-store' not in response.get('Cache-Control', ''):
                response['Cache-Control'] = 'private, no-cache'
            if response.has_header('Expires'):
                del response['Expires']
        return cast(HttpResponse, self.process_response(request, response))


class FetchFromCacheMiddleware(cache.FetchFromCacheMiddleware):
    """``FetchFromCacheMiddleware`` that skips requests with a session."""

    def process_request(self, request: HttpRequest) -> HttpResponse | None:
        """
        Get the response from the cache if the request has no session.

        :param request: The original request.

        :return: The cached response, if available.
        """
        if settings.SESSION_COOKIE_NAME in request.COOKIES:
            request._cache_update_cache = False  # type: ignore
            return None
        return cast(HttpResponse | None, super().process_request(request))


__all__ = [
    'BaseMiddleware', 'UpdateCacheMiddleware', 'FetchFromCacheMiddleware'
]
