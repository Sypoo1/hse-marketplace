from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas.errors import ApiProblem


async def invalid_input(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise exc
    # Не возвращаем введённые пароли и значения токенов в теле ошибки.
    fields = [str(error["loc"][-1]) for error in exc.errors() if error["loc"]]
    problem = ApiProblem(detail="Проверьте введённые данные", fields=fields)
    return JSONResponse(problem.model_dump(), 422)


async def conflict(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse({"detail": "Операция нарушает ограничения данных"}, 409)
