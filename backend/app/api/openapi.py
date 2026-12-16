"""Подсказки Swagger UI и общие ответы API."""

from typing import Any

from app.schemas.errors import ApiProblem

DESCRIPTION = """
**Как войти в Swagger UI**

1. Откройте `POST /api/v1/auth/login` → **Try it out**. Укажите `login` и `password`
   из [README](https://github.com/Sypoo1/hse-marketplace#вход-в-демоверсию).
   Нажмите **Execute**.
2. Скопируйте значение `access_token` без кавычек и префикса `Bearer`.
   Нажмите **Authorize**, вставьте токен в **Value** и выберите **Authorize** → **Close**.
3. Выполните `GET /api/v1/users/me`. При успешном входе вы увидите свой профиль.

Для выхода выполните `POST /api/v1/auth/logout`, затем нажмите **Authorize** → **Logout**.
Сама кнопка **Logout** удаляет токен только из Swagger UI.
"""

# FastAPI добавит пустой вариант к HTTPBearer. В OpenAPI это разрешает запрос без токена.
OPTIONAL_AUTH = {"security": [{}]}

type Responses = dict[int | str, dict[str, Any]]


def problem(description: str, *, example: ApiProblem | None = None) -> dict[str, Any]:
    response: dict[str, Any] = {"model": ApiProblem, "description": description}
    if example is not None:
        response["content"] = {
            "application/json": {"example": example.model_dump(exclude_none=True)}
        }
    return response


def token_error(description: str) -> dict[str, Any]:
    return {
        **problem(description, example=ApiProblem(detail="Войдите в аккаунт заново")),
        "headers": {"WWW-Authenticate": {"schema": {"type": "string", "const": "Bearer"}}},
    }


AUTH_REQUIRED: Responses = {401: token_error("Войдите в аккаунт или обновите токен доступа")}
ADMIN_REQUIRED: Responses = {**AUTH_REQUIRED, 403: problem("Нужны права администратора")}
SELLER_REQUIRED: Responses = {**AUTH_REQUIRED, 403: problem("Нужны права продавца")}
INVALID_TOKEN: Responses = {401: token_error("Переданный токен недействителен или устарел")}
INVALID_INPUT: Responses = {422: problem("Проверьте параметры и тело запроса")}
