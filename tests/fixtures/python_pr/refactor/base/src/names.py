def normalize_name(name: str) -> str:
    return name.strip().lower()


def is_valid_name(name: str) -> bool:
    return bool(normalize_name(name))
