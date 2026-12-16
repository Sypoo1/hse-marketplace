"""Проверка операций и кодов ответа OpenAPI по HTTP-запросам тестов."""

from dataclasses import dataclass, field
from pathlib import Path
from re import Pattern

import pytest
from httpx import Response
from starlette.routing import compile_path

from app.core.config import ROOT
from app.main import app

REPORT = ROOT.parent / "docs" / "api-tests.md"


@dataclass
class Operation:
    method: str
    path: str
    pattern: Pattern[str]
    codes: set[int] = field(default_factory=set)
    tests: set[Path] = field(default_factory=set)

    def record(self, response: Response, source: Path) -> None:
        self.codes.add(response.status_code)
        if response.is_success:
            self.tests.add(source)


operations = pytest.StashKey[list[Operation]]()


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--api-report", action="store_true", help="Проверить все методы и обновить таблицу API"
    )


def pytest_configure(config: pytest.Config) -> None:
    if config.getoption("--api-report"):
        config.stash[operations] = [
            Operation(method.upper(), path, compile_path(path)[0])
            for path, methods in sorted(app.openapi()["paths"].items())
            for method in sorted(methods)
            if method in {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
        ]


@pytest.fixture
def http_hooks(request: pytest.FixtureRequest):
    if operations not in request.config.stash:
        return {}

    async def record(response: Response) -> None:
        req = response.request
        for op in request.config.stash[operations]:
            if op.method == req.method and op.pattern.fullmatch(req.url.path):
                op.record(response, request.path.relative_to(ROOT))
                break

    return {"response": [record]}


def render(items: list[Operation]) -> str:
    lines = [
        "# Проверка методов API",
        "",
        f"Успешные ответы получены для всех {len(items)} операций OpenAPI.",
        "В таблице приведены коды всех ответов и ссылки на модули с успешными вызовами.",
        "Учитываются запросы тестов и их фикстур через HTTPX, включая живой сервер Uvicorn.",
        "Повторная проверка из `backend/` — `uv run --locked pytest --api-report`.",
        "",
        "| Метод и путь | Коды HTTP | Тесты с ответом 2xx |",
        "| --- | --- | --- |",
    ]
    for op in items:
        codes = ", ".join(map(str, sorted(op.codes)))
        tests = ", ".join(f"[{path.stem.removeprefix('test_')}]" for path in sorted(op.tests))
        lines.append(f"| `{op.method} {op.path}` | {codes} | {tests} |")
    lines.append("")
    for path in sorted({path for item in items for path in item.tests}):
        lines.append(f"[{path.stem.removeprefix('test_')}]: ../backend/{path}")
    return "\n".join(lines) + "\n"


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    if exitstatus or operations not in session.config.stash:
        return
    items = session.config.stash[operations]
    missing = [f"{op.method} {op.path}" for op in items if not op.tests]
    print(f"\nOpenAPI 2xx — {len(items) - len(missing)}/{len(items)}")
    if missing or not items:
        print("Без успешного ответа", *missing, sep="\n")
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
        return
    # Swagger UI помечает ответ как Undocumented, если есть только общее описание 4XX.
    paths = app.openapi()["paths"]
    undocumented = [
        f"{op.method} {op.path} → {code}"
        for op in items
        for code in sorted(op.codes)
        if str(code) not in paths[op.path][op.method.lower()]["responses"]
    ]
    if undocumented:
        print("Коды без описания в OpenAPI", *undocumented, sep="\n")
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
        return
    REPORT.write_text(render(items), encoding="utf-8")
