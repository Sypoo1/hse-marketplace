import logging
from uuid import UUID

from app.core.http import log


async def test_request_log_and_cache_policy(client, caplog):
    marker = "sensitive-marker"
    caplog.set_level(logging.INFO, logger=log.name)
    responses = [
        await client.post("auth/login", json={"login": marker, "password": marker}),
        await client.get(f"products?q={marker}"),
        await client.get(f"products/{marker}"),
        await client.get(f"unknown/{marker}"),
        await client.get("users/me", headers={"Authorization": f"Bearer {marker}"}),
    ]
    assert [r.status_code for r in responses] == [401, 200, 422, 404, 401]
    assert (await client.get("health")).is_success
    records = [r.getMessage() for r in caplog.records if r.name == log.name]
    assert len(records) == len(responses)
    assert "route=/api/v1/products/{product_id}" in records[2]
    assert "route=unknown" in records[3]
    ids = set()
    for response, line in zip(responses, records, strict=True):
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-content-type-options"] == "nosniff"
        request_id = response.headers["x-request-id"]
        assert UUID(hex=request_id).version == 4
        ids.add(request_id)
        assert f"request={request_id}" in line
        assert f"status={response.status_code}" in line
        assert f"method={response.request.method}" in line
        assert "headers_ms=" in line
        assert marker not in line
    assert len(ids) == len(responses)
