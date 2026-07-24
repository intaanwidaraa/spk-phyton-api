import math
from typing import List

def geometric_mean(values: List[float]) -> float:
    if not values:
        return 0.0
    product = 1.0
    for v in values:
        # Avoid zero or negative values in geometric mean
        product *= max(v, 0.000001)
    return product ** (1.0 / len(values))

def safe_divide(a: float, b: float) -> float:
    if b == 0:
        return 0.0
    return a / b

def devsq(values: List[float], mean_value: float) -> float:
    if not values:
        return 0.0
    return sum((v - mean_value) ** 2 for v in values)

def round_safe(value: float, precision: int = 4) -> float:
    return round(value, precision)
