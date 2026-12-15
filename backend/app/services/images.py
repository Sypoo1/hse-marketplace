import logging
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from PIL import Image, ImageOps
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.models.catalog import Product
from app.schemas.catalog import ManagedProduct
from app.services.catalog import save_product

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 16_000_000


def transcode(content: bytes) -> bytes:
    """Декодируем реальный формат, ограничиваем размер и удаляем метаданные."""
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "Загрузите файл размером до 5 МБ")
    try:
        with Image.open(BytesIO(content), formats=["JPEG", "PNG", "WEBP"]) as img:
            if img.width * img.height > MAX_PIXELS:
                raise HTTPException(422, "Изображение больше 16 мегапикселей")
            photo = ImageOps.exif_transpose(img)
            photo.thumbnail((1440, 1440))
            output = BytesIO()
            photo.convert("RGBA").save(output, format="WEBP", quality=88)
            return output.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise HTTPException(422, "Выберите изображение JPEG, PNG или WebP") from error


def store_image(directory: Path, body: bytes) -> str:
    filename = uuid4().hex + ".webp"
    (directory / filename).write_bytes(body)
    return "uploads/" + filename


async def discard_upload(directory: Path, path: str | None) -> None:
    # Демофотография может использоваться сразу несколькими карточками.
    if not path or not path.startswith("uploads/"):
        return
    try:
        await run_in_threadpool((directory / Path(path).name).unlink, missing_ok=True)
    except OSError:
        logging.getLogger(__name__).warning("Не удалось удалить неиспользуемое фото")


async def replace_image(
    db: AsyncSession, product: Product, directory: Path, body: bytes
) -> ManagedProduct:
    previous = product.image_path
    try:
        path = await run_in_threadpool(store_image, directory, body)
    except OSError as exc:
        logging.getLogger(__name__).warning("Ошибка записи фотографии errno=%s", exc.errno)
        raise HTTPException(503, "Фотографию не удалось сохранить. Попробуйте позже") from exc
    product.image_path = path
    try:
        result = await save_product(db, product)
    except Exception:
        await discard_upload(directory, path)
        raise
    await discard_upload(directory, previous)
    return result
