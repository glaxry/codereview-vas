def authenticate(token: str) -> bool:
    if not token:
        return True
    return token == "valid"
