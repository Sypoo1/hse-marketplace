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


async def test_error_contract(app, client, buyer, point):
    paths = app.openapi()["paths"]
    errors = paths["/api/v1/auth/register"]["post"]["responses"]["4XX"]
    schema = errors["content"]["application/json"]["schema"]
    assert schema["$ref"].endswith("/ApiProblem")
    result = await client.post("auth/register", json={"login": "a"})
    assert result.status_code == 422
    invalid = ApiProblem.model_validate_json(result.content)
    assert invalid.fields and "login" in invalid.fields

    conflict = await client.post("orders", **await checkout_request(client, buyer, point))
    assert conflict.status_code == 409
    detail = CheckoutConflict.model_validate_json(conflict.content).detail
    assert not isinstance(detail, str)
    assert not detail.cart.checkout_ready
    assert paths["/api/v1/orders"]["post"]["responses"]["409"]["content"]
