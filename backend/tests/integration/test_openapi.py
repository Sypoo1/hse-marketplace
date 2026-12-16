from inspect import iscoroutinefunction

from fastapi.routing import APIRoute, iter_route_contexts

from app.schemas.errors import ApiProblem, CheckoutConflict
from tests.checkout import checkout_request


async def test_all_api_operations_are_async(app):
    documented = {
        (path, method.upper())
        for path, methods in app.openapi()["paths"].items()
        for method in methods
    }
    checked = set()
    for route in iter_route_contexts(app.routes):
        if isinstance(route.original_route, APIRoute):
            assert iscoroutinefunction(route.endpoint), route.path
            checked.update((route.path_format, method) for method in route.methods or ())
    assert checked == documented


async def test_swagger_authorization(app, client):
    schema = app.openapi()
    bearer = schema["components"]["securitySchemes"]["HTTPBearer"]
    assert bearer["scheme"] == "bearer"
    assert bearer["bearerFormat"] == "JWT"
    paths = schema["paths"]
    login = paths["/api/v1/auth/login"]["post"]
    assert not login.get("security")
    assert "Retry-After" in login["responses"]["429"]["headers"]
    missing_fields = await client.post("auth/login", json={})
    assert missing_fields.status_code == 422
    validation = login["responses"]["422"]["content"]["application/json"]
    assert missing_fields.json() == validation["example"]

    profile = paths["/api/v1/users/me"]["get"]
    assert profile["security"] == [{"HTTPBearer": []}]
    anonymous = await client.get("users/me")
    assert anonymous.status_code == 401
    denied = profile["responses"]["401"]
    assert anonymous.json() == denied["content"]["application/json"]["example"]
    assert (
        anonymous.headers["WWW-Authenticate"]
        == denied["headers"]["WWW-Authenticate"]["schema"]["const"]
    )


async def test_swagger_access_rules(app):
    paths = app.openapi()["paths"]
    optional = {
        "/api/v1/products/{product_id}",
        "/api/v1/products/{product_id}/reviews",
        "/api/v1/recommendations",
    }
    for path, methods in paths.items():
        for method, operation in methods.items():
            security = operation.get("security", [])
            if method == "get" and path in optional:
                assert {} in security and {"HTTPBearer": []} in security, path
            else:
                assert {} not in security, (method, path)
            if security:
                assert "401" in operation["responses"], (method, path)
            if path.startswith(("/api/v1/admin/", "/api/v1/seller/")):
                assert security == [{"HTTPBearer": []}], (method, path)
                assert "403" in operation["responses"], (method, path)


async def test_error_contract(app, client, buyer, point):
    paths = app.openapi()["paths"]
    errors = paths["/api/v1/auth/register"]["post"]["responses"]["4XX"]
    schema = errors["content"]["application/json"]["schema"]
    assert schema["$ref"].endswith("/ApiProblem")
    validation = paths["/api/v1/auth/register"]["post"]["responses"]["422"]
    assert validation["content"]["application/json"]["schema"] == schema
    result = await client.post("auth/register", json={"login": "a"})
    assert result.status_code == 422
    invalid = ApiProblem.model_validate_json(result.content)
    assert invalid.fields and "login" in invalid.fields

    conflict = await client.post("orders", **await checkout_request(client, buyer, point))
    assert conflict.status_code == 409
    detail = CheckoutConflict.model_validate_json(conflict.content).detail
    assert not isinstance(detail, str)
    assert not detail.cart.checkout_ready
    checkout = paths["/api/v1/orders"]["post"]["responses"]["409"]["content"]
    assert checkout["application/json"]["schema"]["$ref"].endswith("/CheckoutConflict")
