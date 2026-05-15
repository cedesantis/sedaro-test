import pytest
from store import QRangeStore


def test_single_range_hit():
    store = QRangeStore()
    store[0, 3] = 'A'
    assert store[1] == ['A']


def test_left_inclusive_bound():
    store = QRangeStore()
    store[0, 3] = 'A'
    assert store[0] == ['A']


def test_right_exclusive_bound():
    store = QRangeStore()
    store[0, 3] = 'A'
    with pytest.raises(IndexError):
        store[3]


def test_multiple_overlapping_ranges():
    store = QRangeStore()
    store[0, 3] = 'A'
    store[0, 2] = 'B'
    result = store[1]
    assert 'A' in result
    assert 'B' in result


def test_non_overlapping_ranges():
    store = QRangeStore()
    store[0, 2] = 'A'
    store[2, 4] = 'B'
    assert store[0] == ['A']
    assert store[2] == ['B']


def test_not_found_raises():
    store = QRangeStore()
    store[0, 3] = 'A'
    with pytest.raises(IndexError):
        store[5]


def test_empty_store_raises():
    store = QRangeStore()
    with pytest.raises(IndexError):
        store[0]


def test_invalid_range_raises():
    store = QRangeStore()
    with pytest.raises(IndexError):
        store[3, 1] = 'bad'


def test_equal_bounds_raises():
    store = QRangeStore()
    with pytest.raises(IndexError):
        store[2, 2] = 'bad'


def test_len():
    store = QRangeStore()
    store[0, 1] = 'A'
    store[1, 2] = 'B'
    assert len(store) == 2


def test_float_keys():
    store = QRangeStore()
    store[0.0, 0.01] = 'step'
    assert store[0.005] == ['step']
