from io import BytesIO
from unittest.mock import AsyncMock, Mock

from fastapi import HTTPException
from PIL import Image

from app.services import images
from tests.accounts import new_seller
from tests.products import create_product


def upload(color):
    data = BytesIO()
    Image.new("RGB", (80, 60), color).save(data, "PNG")
    return {"file": ("../../bad.jpg", data.getvalue(), "image/jpeg")}


async def test_image_upload(client, admin, seller):
    product = await create_product(client, seller)
    url = f"seller/products/{product['id']}/image"
    other = await new_seller(client, admin, "else")
    assert (await client.put(url, headers=other, files=upload("red"))).status_code == 404
    res = await client.put(url, headers=seller, files=upload("red"))
    assert res.status_code == 200
    image = res.json()["image_url"]
    assert image.startswith("/media/uploads/") and "bad" not in image
    response = await client.get("http://test" + image)
    assert response.status_code == 200 and response.headers["content-type"] == "image/webp"
    assert Image.open(BytesIO(response.content)).size == (80, 60)
    fake = {"file": ("a.jpg", b"not an image", "image/jpeg")}
    assert (await client.put(url, headers=seller, files=fake)).status_code == 422
    large = {"file": ("a.jpg", b"a" * (5 * 1024 * 1024 + 1), "image/jpeg")}
    assert (await client.put(url, headers=seller, files=large)).status_code == 413
    detail = await client.get(f"products/{product['id']}")
    assert detail.json()["image_url"] == image
    replacement = await client.put(url, headers=seller, files=upload("white"))
    assert replacement.json()["image_url"] != image
    assert (await client.get("http://test" + image)).status_code == 404


async def test_image_pixel_limit(client, seller, settings, monkeypatch):
    item = await create_product(client, seller)
    url = f"seller/products/{item['id']}/image"
    # Маленький снимок проверяет границу без выделения памяти под 16 мегапикселей.
    monkeypatch.setattr(images, "MAX_PIXELS", 80 * 60 - 1)
    rejected = await client.put(url, headers=seller, files=upload("red"))
    assert rejected.status_code == 422
    assert not list(settings.media_dir.iterdir())
    monkeypatch.setattr(images, "MAX_PIXELS", 80 * 60)
    accepted = await client.put(url, headers=seller, files=upload("red"))
    assert accepted.status_code == 200
    assert accepted.json()["image_url"].startswith("/media/uploads/")


async def test_image_rollback(client, seller, settings, monkeypatch):
    item = await create_product(client, seller)
    url = f"seller/products/{item['id']}/image"
    first = await client.put(url, headers=seller, files=upload("red"))
    original = first.json()["image_url"]
    before = list(settings.media_dir.iterdir())
    failed = AsyncMock(side_effect=HTTPException(409, "Конфликт сохранения"))
    monkeypatch.setattr(images, "save_product", failed)
    assert (await client.put(url, headers=seller, files=upload("blue"))).status_code == 409
    assert list(settings.media_dir.iterdir()) == before
    monkeypatch.setattr(images, "store_image", Mock(side_effect=OSError()))
    assert (await client.put(url, headers=seller, files=upload("blue"))).status_code == 503
    detail = await client.get(f"products/{item['id']}")
    assert detail.json()["image_url"] == original
    assert (await client.get("http://test" + original)).status_code == 200
