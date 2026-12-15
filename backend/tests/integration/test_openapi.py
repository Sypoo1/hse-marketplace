from app.schemas.errors import ApiProblem, CheckoutConflict
from tests.checkout import checkout_request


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
