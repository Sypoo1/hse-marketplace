# Проверка методов API

Успешные ответы получены для всех 44 операций OpenAPI.
В таблице приведены коды всех ответов и ссылки на модули с успешными вызовами.
Учитываются запросы тестов и их фикстур через HTTPX, включая живой сервер Uvicorn.
Повторная проверка из `backend/` — `uv run --locked pytest --api-report`.

| Метод и путь | Коды HTTP | Тесты с ответом 2xx |
| --- | --- | --- |
| `GET /api/v1/admin/orders` | 200, 403 | [sales] |
| `POST /api/v1/admin/pickup-points` | 201, 403, 409, 422 | [e2e], [checkout], [events], [idempotency], [input], [openapi], [pickup], [reviews], [sales] |
| `GET /api/v1/admin/products` | 200, 403 | [catalog] |
| `PATCH /api/v1/admin/products/{product_id}` | 200, 403, 404, 422 | [cart], [catalog], [checkout] |
| `GET /api/v1/admin/promotions/banner` | 200, 403 | [banner] |
| `PUT /api/v1/admin/promotions/banner` | 200, 403, 404, 409, 422 | [banner] |
| `GET /api/v1/admin/sellers` | 200, 403 | [sellers] |
| `POST /api/v1/admin/sellers` | 201, 401, 403, 404, 409 | [e2e], [banner], [cart], [catalog], [checkout], [events], [idempotency], [images], [input], [recommendations], [reviews], [sales], [seller_products], [sellers], [tasks], [views] |
| `POST /api/v1/auth/browser/login` | 200, 401, 403, 422 | [browser] |
| `POST /api/v1/auth/browser/refresh` | 200, 401, 403 | [browser] |
| `POST /api/v1/auth/change-password` | 204, 400, 422 | [auth], [browser] |
| `POST /api/v1/auth/login` | 200, 401, 422, 429, 503 | [e2e], [auth], [banner], [cart], [catalog], [checkout], [events], [idempotency], [images], [input], [login_limits], [openapi], [pickup], [recommendations], [reviews], [sales], [seed], [seller_products], [sellers], [tasks], [views] |
| `POST /api/v1/auth/logout` | 204 | [auth], [browser], [idempotency] |
| `POST /api/v1/auth/refresh` | 200, 401 | [auth] |
| `POST /api/v1/auth/register` | 201, 409, 422 | [e2e], [auth], [banner], [browser], [cart], [catalog], [checkout], [events], [idempotency], [images], [input], [login_limits], [openapi], [pickup], [recommendations], [reviews], [sales], [seller_products], [sellers], [tasks], [views] |
| `GET /api/v1/cart` | 200, 401 | [e2e], [cart], [checkout], [events], [idempotency], [input], [openapi], [reviews], [sales] |
| `GET /api/v1/cart/items` | 200, 401, 422 | [cart] |
| `POST /api/v1/cart/items` | 201, 409, 422 | [e2e], [cart], [checkout], [events], [idempotency], [input], [reviews], [sales] |
| `DELETE /api/v1/cart/items/{product_id}` | 204 | [cart], [idempotency] |
| `PATCH /api/v1/cart/items/{product_id}` | 200, 404, 409, 422 | [cart], [idempotency] |
| `GET /api/v1/categories` | 200 | [catalog] |
| `GET /api/v1/health` | 200 | [health], [http] |
| `GET /api/v1/orders` | 200 | [e2e], [checkout], [idempotency], [input], [sales] |
| `POST /api/v1/orders` | 201, 401, 409, 422 | [e2e], [checkout], [events], [idempotency], [reviews], [sales] |
| `GET /api/v1/orders/{order_id}` | 200, 404 | [e2e], [checkout], [events], [sales] |
| `GET /api/v1/orders/{order_id}/events` | 200, 401, 404 | [e2e], [events] |
| `GET /api/v1/pickup-points` | 200 | [pickup], [seed] |
| `GET /api/v1/products` | 200, 422 | [catalog], [http], [input], [reviews], [seed] |
| `GET /api/v1/products/{product_id}` | 200, 404, 422 | [e2e], [catalog], [checkout], [idempotency], [images], [recommendations], [reviews], [seed], [tasks], [views] |
| `GET /api/v1/products/{product_id}/reviews` | 200 | [reviews] |
| `POST /api/v1/products/{product_id}/reviews` | 201, 403, 409, 422 | [e2e], [reviews] |
| `PATCH /api/v1/products/{product_id}/reviews/me` | 200, 403, 404 | [reviews] |
| `GET /api/v1/promotions` | 200 | [banner], [input], [seed] |
| `GET /api/v1/recommendations` | 200, 422 | [recommendations], [tasks] |
| `GET /api/v1/seller/orders` | 200, 403 | [e2e], [sales] |
| `PATCH /api/v1/seller/orders/{part_id}` | 200, 404, 409, 422 | [e2e], [checkout], [events], [idempotency], [reviews], [sales] |
| `GET /api/v1/seller/products` | 200, 401 | [catalog] |
| `POST /api/v1/seller/products` | 201, 422 | [e2e], [banner], [cart], [catalog], [checkout], [events], [idempotency], [images], [input], [recommendations], [reviews], [sales], [seller_products], [tasks], [views] |
| `DELETE /api/v1/seller/products/{product_id}` | 204, 404 | [banner], [catalog], [checkout], [seller_products], [tasks], [views] |
| `GET /api/v1/seller/products/{product_id}` | 200, 403, 404 | [catalog], [checkout], [seller_products] |
| `PATCH /api/v1/seller/products/{product_id}` | 200, 404, 422 | [banner], [cart], [catalog], [checkout], [seed], [seller_products] |
| `PUT /api/v1/seller/products/{product_id}/image` | 200, 404, 409, 413, 422, 503 | [images] |
| `GET /api/v1/users/me` | 200, 401 | [auth], [browser], [seed], [sellers], [views] |
| `GET /api/v1/users/me/views` | 200, 401 | [views] |

[e2e]: ../backend/examples/test_e2e.py
[auth]: ../backend/tests/integration/test_auth.py
[banner]: ../backend/tests/integration/test_banner.py
[browser]: ../backend/tests/integration/test_browser.py
[cart]: ../backend/tests/integration/test_cart.py
[catalog]: ../backend/tests/integration/test_catalog.py
[checkout]: ../backend/tests/integration/test_checkout.py
[events]: ../backend/tests/integration/test_events.py
[health]: ../backend/tests/integration/test_health.py
[http]: ../backend/tests/integration/test_http.py
[idempotency]: ../backend/tests/integration/test_idempotency.py
[images]: ../backend/tests/integration/test_images.py
[input]: ../backend/tests/integration/test_input.py
[login_limits]: ../backend/tests/integration/test_login_limits.py
[openapi]: ../backend/tests/integration/test_openapi.py
[pickup]: ../backend/tests/integration/test_pickup.py
[recommendations]: ../backend/tests/integration/test_recommendations.py
[reviews]: ../backend/tests/integration/test_reviews.py
[sales]: ../backend/tests/integration/test_sales.py
[seed]: ../backend/tests/integration/test_seed.py
[seller_products]: ../backend/tests/integration/test_seller_products.py
[sellers]: ../backend/tests/integration/test_sellers.py
[tasks]: ../backend/tests/integration/test_tasks.py
[views]: ../backend/tests/integration/test_views.py
