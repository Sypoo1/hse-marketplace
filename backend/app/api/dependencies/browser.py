"""Вкладки профиля используют одну HttpOnly cookie для обновления сессии."""

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request, Response

from app.core.config import Settings
from app.schemas.auth import AccessToken, Tokens

COOKIE_PATH = "/api/v1/auth/browser/refresh"
Tab = Annotated[
    UUID | None,
    Header(
        alias="X-Polka-Tab",
        description="Чтобы удалить cookie, укажите UUID, с которым вошли на витрину.",
    ),
]


@dataclass(frozen=True)
class BrowserSession:
    request: Request
    response: Response
    name: str

    @property
    def settings(self) -> Settings:
        return self.request.app.state.settings

    @property
    def refresh_token(self) -> str | None:
        return self.request.cookies.get(self.name)

    def grant(self, pair: Tokens) -> AccessToken:
        url = self.request.url
        local_http = url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
        self.response.set_cookie(
            self.name,
            pair.refresh_token,
            path=COOKIE_PATH,
            httponly=True,
            secure=not local_http,
            samesite="strict",
        )
        return AccessToken(access_token=pair.access_token)


async def browser_cookie(
    request: Request,
    response: Response,
    tab: Annotated[
        UUID,
        Header(
            alias="X-Polka-Tab", description="Один и тот же UUID для входа и обновления сеанса."
        ),
    ],
) -> BrowserSession:
    # Имя заголовка сохранено для клиентов API v1. Теперь вкладки передают общую метку.
    origin = request.headers.get("origin")
    if origin and origin != f"{request.url.scheme}://{request.url.netloc}":
        raise HTTPException(403, "Войдите на сайте магазина")
    return BrowserSession(request, response, cookie_name(tab))


Browser = Annotated[BrowserSession, Depends(browser_cookie)]


def cookie_name(tab: UUID) -> str:
    return f"polka_refresh_{tab.hex}"


async def forget_cookie(response: Response, tab: Tab = None) -> None:
    if tab is not None:
        response.delete_cookie(
            cookie_name(tab), path=COOKIE_PATH, httponly=True, samesite="strict"
        )
