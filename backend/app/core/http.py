"""Метаданные запросов API без содержимого форм, URL и заголовков клиента."""

import logging
from time import perf_counter
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

log = logging.getLogger("uvicorn.error.market")
METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"}


class ApiMetadata:
    def __init__(self, app: ASGIApp, prefix: str):
        self.app = app
        self.prefix = prefix

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            await self.app(scope, receive, send)
            return

        request_id = uuid4().hex
        start = perf_counter()
        started = False

        async def send_with_headers(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
                headers["Cache-Control"] = "no-store"
                headers["X-Content-Type-Options"] = "nosniff"
                started = True
                # Для SSE важно видеть время до заголовков, не длительность подписки.
                self.record(scope, request_id, message["status"], start)
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        finally:
            if not started:
                self.record(scope, request_id, 500, start)

    def record(self, scope: Scope, request_id: str, status: int, start: float) -> None:
        # Вложенный роутер FastAPI может вернуть шаблон без общего префикса.
        route = getattr(scope.get("route"), "path", "unknown")
        if route.startswith("/") and not route.startswith(self.prefix):
            route = self.prefix + route
        if route == f"{self.prefix}/health" and status == 200:
            return
        log.info(
            "request=%s method=%s route=%s status=%d headers_ms=%.1f",
            request_id,
            scope["method"] if scope["method"] in METHODS else "OTHER",
            route,
            status,
            (perf_counter() - start) * 1000,
        )
