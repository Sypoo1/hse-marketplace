"""Для каждой вкладки выбираем свою cookie, не сохраняя секрет в Web Storage."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request, Response

from app.schemas.auth import AccessToken, Tokens

COOKIE_PATH = "/api/v1/auth/browser/refresh"
Tab = Annotated[UUID | None, Header(alias="X-Polka-Tab")]


async def browser_cookie(
    request: Request, tab: Annotated[UUID, Header(alias="X-Polka-Tab")]
) -> str:
    # Явный нестандартный заголовок обязателен. Сайт и API имеют общий origin.
    origin = request.headers.get("origin")
    if origin and origin != f"{request.url.scheme}://{request.url.netloc}":
        raise HTTPException(403, "Войдите на сайте магазина")
    return cookie_name(tab)


BrowserCookie = Annotated[str, Depends(browser_cookie)]


def cookie_name(tab: UUID) -> str:
    return f"polka_refresh_{tab.hex}"


def browser_access(
    request: Request, response: Response, name: str, pair: Tokens
) -> AccessToken:
    local_http = request.url.scheme == "http" and request.url.hostname in {
        "localhost",
        "127.0.0.1",
        "::1",
    }
    response.set_cookie(
        name,
        pair.refresh_token,
        path=COOKIE_PATH,
        httponly=True,
        secure=not local_http,
        samesite="strict",
    )
    return AccessToken(access_token=pair.access_token)


def forget_cookie(response: Response, tab: UUID | None) -> None:
    if tab is not None:
        response.delete_cookie(
            cookie_name(tab), path=COOKIE_PATH, httponly=True, samesite="strict"
        )
