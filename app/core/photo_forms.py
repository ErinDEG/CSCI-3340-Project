from io import BytesIO
from uuid import uuid4

from PIL import Image, ImageOps
from django import forms
from django.core.files.base import ContentFile
from django.db.models.fields.files import FieldFile


class PhotoUploadMixin:
    """Validate and resize photos shared by EasyBorrow and Lost & Found."""

    def clean_photo(self):
        upload = self.cleaned_data.get("photo")
        # On edits, Django passes back the saved file when the photo field is untouched.
        if not upload or isinstance(upload, FieldFile):
            return upload
        if upload.size > 8 * 1024 * 1024:
            raise forms.ValidationError("Choose a photo under 8 MB.")
        try:
            with Image.open(upload) as image:
                if image.width * image.height > 25000000:
                    raise forms.ValidationError("Choose a photo under 25 megapixels.")
                image.thumbnail((1400, 1400))
                photo = ImageOps.exif_transpose(image).convert("RGB")
                # Save a new JPEG without the original image metadata.
                buffer = BytesIO()
                photo.save(buffer, "JPEG", quality=85)
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            raise forms.ValidationError("This photo could not be read.") from exc
        return ContentFile(buffer.getvalue(), name=f"{uuid4().hex}.jpg")
