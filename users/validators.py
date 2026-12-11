import re
from urllib.parse import urlparse

from django.core.exceptions import ValidationError

PHONE_RE = re.compile(r"^(\+7|8)(\d{10})$")


def normalize_phone(value):
    """8XXXXXXXXXX и +7XXXXXXXXXX приводим к виду +7XXXXXXXXXX."""
    value = re.sub(r"[\s\-()]", "", value or "")
    match = PHONE_RE.match(value)
    if not match:
        raise ValidationError("Телефон должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX")
    return "+7" + match.group(2)


def validate_github_url(value):
    if not value:
        return
    host = urlparse(value).netloc.lower()
    if host not in ("github.com", "www.github.com"):
        raise ValidationError("Ссылка должна вести на GitHub")
