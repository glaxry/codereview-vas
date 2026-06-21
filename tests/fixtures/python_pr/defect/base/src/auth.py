def authenticate(token: str) -> bool:
    if not token:
        return False
    return token == "valid"
