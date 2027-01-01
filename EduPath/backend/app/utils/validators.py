from urllib.parse import urlparse


def validate_resource_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def normalize_skill(value: str) -> str:
    return " ".join(value.strip().split()).casefold()
