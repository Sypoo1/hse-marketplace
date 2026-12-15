# Разработка и проверка

[Запуск витрины](../README.md) · [Архитектура](architecture.md) · [Методы и тесты](api-tests.md)

Все команды выполняются из корня репозитория. Здесь используется `docker-compose`. Для установки с плагином замените его на `docker compose`.

## Локальный стенд

Для запуска в фоне с ожиданием готовности выполните

```sh
docker-compose up --build -d --wait --wait-timeout 150
```

PostgreSQL и Redis доступны внутри сети Compose. На компьютере открыты только порты [витрины](http://127.0.0.1:8080) и [API](http://127.0.0.1:8000/docs) на петлевом интерфейсе. Если один из них занят, можно выбрать другие порты.

```sh
WEB_PORT=8081 API_PORT=8001 docker-compose up --build
```

Конфигурацию можно сохранить в локальном `.env` по [образцу](../.env.example). Файл исключён из Git. Ограничьте доступ к нему своей учётной записью, например командой `chmod 600 .env`. Для пустого магазина укажите `MARKET_DEMO=false`, собственный `MARKET_ADMIN_PASSWORD` длиной 8–128 символов и отдельный `MARKET_DB_PASSWORD`. Для пароля PostgreSQL используйте случайную строку из латинских букв, цифр, `-` и `_`, поскольку она входит в URL подключения. Затем запустите `docker-compose -p polka-empty up --build`. Измените порты, если первый стенд продолжает работать.

- При первом запуске без демоданных будут доступны категории и вход под `admin`. Зарегистрируйте покупателя, назначьте его владельцем магазина, добавьте ПВЗ и опубликуйте товар в кабинете продавца.
- Миграции применяются при запуске `init`. [Начальное заполнение](../backend/app/scripts/seed.py) создаёт пользователей только в пустой БД. В режиме `MARKET_DEMO=false` запуск с демокаталогом или учебным паролем администратора прерывается. Новое имя проекта Compose даёт отдельные тома.
- После инициализации можно убрать `MARKET_ADMIN_PASSWORD` из `.env` и пересоздать `init` при следующем запуске. Пароль администратора меняют в профиле. Пароль PostgreSQL задаётся только при создании тома, затем для подключения требуется прежнее значение. Переменные окружения контейнера доступны оператору Docker.
- Флаг деморежима управляет начальным заполнением БД. Форма входа одинакова в обоих режимах. Для публичного размещения демопароли и настройки локального стенда непригодны.
- Если рядом лежит ещё один файл Compose, конфигурацию можно указать явно через `docker-compose -f compose.yaml up --build`.

Состояние и последние сообщения сервисов доступны через Compose.

```sh
docker-compose ps -a
docker-compose logs --tail 50 init api web worker beat
curl -fsS http://127.0.0.1:8080/api/v1/health
```

При успешном запуске `init` завершается с кодом 0. API возвращает `{"status":"ok"}` после запроса к PostgreSQL. Примерно через минуту в логах `worker` появится результат задачи `marketplace.refresh_popularity`. Остановка через `docker-compose down` сохраняет именованные тома `database` и `uploads`.

## Проверки кода

Для разработки нужны Python 3.13, [uv](https://docs.astral.sh/uv/), Node.js 22 с npm и Docker Compose. Версии зависимостей зафиксированы в [uv.lock](../backend/uv.lock) и [package-lock.json](../frontend/package-lock.json).

```sh
uv sync --directory backend --locked
npm ci --prefix frontend --ignore-scripts --no-audit --no-fund --maxsockets=5
uv run --project backend --locked pre-commit run --all-files
npm --prefix frontend test
npm --prefix frontend run build
```

[Локальные проверки](../.pre-commit-config.yaml) запускают Ruff, ty, сверку типов OpenAPI, TypeScript и Prettier. Их можно запустить без установки Git-хука. [GitHub Actions](../.github/workflows/ci.yml) дополнительно выполняет тесты API и проверяет запуск приложения через Compose.

## Тесты с PostgreSQL и Redis

[Тестовый Compose](../compose.test.yaml) поднимает свои экземпляры на портах `55439` и `56379`. В [фикстурах](../backend/conftest.py) каждый интеграционный тест получает отдельную БД с миграциями, собственный префикс Redis и временный каталог загрузок. Работающий демонстрационный стенд можно оставить включённым.

```sh
docker-compose -f compose.test.yaml up -d --wait
uv run --directory backend --locked pytest --api-report --cov=app --cov-report=term-missing:skip-covered
git diff --exit-code -- docs/api-tests.md
docker-compose -f compose.test.yaml down
```

Параметр `--api-report` собирает ответы HTTPX, сравнивает пары «метод и путь» с OpenAPI и обновляет [таблицу покрытия](api-tests.md). Если хотя бы одна операция осталась без успешного запроса, проверка завершится с ошибкой. Параметр `--cov=app` отдельно измеряет покрытие кода Python.

Чтобы выполнить только [сквозные тесты](../backend/examples/test_e2e.py), запустите их при работающих тестовых сервисах.

```sh
uv run --directory backend --locked pytest examples/test_e2e.py
```

Тесты запускают Uvicorn на свободном порту. Первый оформляет покупку в двух магазинах, проверяет суммы, пустую корзину, событие через SSE, переподключение и право на отзыв. Второй закрывает ответ после заголовков, заново наполняет корзину и восемь раз параллельно повторяет оплату с исходным ключом. Сценарий проверки в браузере приведён в [плане защиты](plan.md#сценарий-защиты).

## Нагрузочная проверка

[Пример с HTTPX](../backend/examples/load.py) обращается только к локальной демоверсии на порту `58080`. Убедитесь, что порты `58080` и `58008` свободны. Для проверки нужен отдельный проект Compose с исходным баннером, карточкой № 13 и учебной учётной записью `buyer2`.

```sh
WEB_PORT=58080 API_PORT=58008 MARKET_DEMO=true docker-compose -p polka-load -f compose.yaml up --build -d --wait --wait-timeout 160
uv run --directory backend --locked python -m examples.load --sustained
docker-compose -p polka-load -f compose.yaml down
```

Скрипт входит, открывает карточку № 13 для персонализации и в конце выходит из аккаунта. После прогрева проверяет десять вариантов чтения через Nginx при 1, 8 и 24 клиентах. Флаг `--sustained` добавляет 12 000 запросов. Измеряем время до получения ответа целиком и проверяем HTTP 200 и наличие ожидаемого поля. Время подготовки и выхода в измерения не входит. [Последний замер и ограничения](audit.md#нагрузка).

## Изменение API и интерфейса

После изменения [маршрутов](../backend/app/api/v1) или [схем](../backend/app/schemas) обновите типы клиента из приложения FastAPI и проверьте сборку. Для генерации работающая БД не нужна.

```sh
npm --prefix frontend run generate
npm --prefix frontend run build
```

Файл [schema.d.ts](../frontend/src/api/schema.d.ts) генерирует `openapi-typescript`. Код авторизации и обработки ошибок находится в [client.ts](../frontend/src/api/client.ts). Для разработки интерфейса на фоне работающего Compose запустите `npm --prefix frontend run dev`. Vite проксирует `/api` и `/media` на порт 8000. Другой адрес задаётся через `API_URL`.
