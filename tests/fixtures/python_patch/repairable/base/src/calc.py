def divide(dividend: float, divisor: float) -> float:
    if divisor == 0:
        raise ValueError("divisor must be non-zero")
    return dividend / divisor
