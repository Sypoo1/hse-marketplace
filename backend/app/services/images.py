from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from PIL import Image, ImageOps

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
