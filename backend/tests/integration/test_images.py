from io import BytesIO

from PIL import Image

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
