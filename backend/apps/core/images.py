import io
import uuid
import warnings

from django.conf import settings
from PIL import Image, ImageOps

from .exceptions import DomainError
from .storage import get_storage

ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP")


class ImageService:
    """Validates uploads and re-encodes them, so only real images are ever stored."""

    def __init__(self, storage=None):
        self.storage = storage or get_storage()

    def store(self, upload, folder, max_size):
        if upload is None:
            raise DomainError("Choose an image to upload.", "image_missing")
        if upload.size > settings.MAX_IMAGE_BYTES:
            raise DomainError("Images can be at most 5 MB.", "image_too_large")
        data = self._encode(upload, max_size)
        key = f"{folder}/{uuid.uuid4().hex}.webp"
        self.storage.put(key, data, "image/webp")
        return key

    def replace(self, old_key, upload, folder, max_size):
        key = self.store(upload, folder, max_size)
        self.remove(old_key)
        return key

    def remove(self, key):
        if key:
            self.storage.delete(key)

    @staticmethod
    def _encode(upload, max_size):
        try:
            with warnings.catch_warnings():
                # Treat a decompression bomb as an invalid image.
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                image = Image.open(upload, formats=ALLOWED_FORMATS)
                image = ImageOps.exif_transpose(image).convert("RGB")
        except Exception as exc:
            raise DomainError("Upload a JPEG, PNG or WebP image.", "image_invalid") from exc
        image.thumbnail((max_size, max_size))
        buffer = io.BytesIO()
        image.save(buffer, "WEBP", quality=84)
        return buffer.getvalue()
