def normalize_name(raw_name: str) -> str:
    normalized = raw_name.strip()
    return normalized.lower()


def is_valid_name(name: str) -> bool:
    return bool(normalize_name(name))
