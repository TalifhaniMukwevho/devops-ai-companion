import pytest


def calculate_average(values: list[float]) -> float:
    if not values:
        raise ValueError("values must not be empty")
    return sum(values) / len(values)


def test_calculate_average_for_non_empty_values():
    assert calculate_average([2.0, 4.0, 6.0]) == 4.0


def test_calculate_average_rejects_empty_values():
    with pytest.raises(ValueError, match="values must not be empty"):
        calculate_average([])