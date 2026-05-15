import pytest
from app import _expand_sweep, _set_nested


def test_set_nested_single_level():
    d = {'x': 0}
    _set_nested(d, 'x', 99)
    assert d['x'] == 99


def test_set_nested_two_levels():
    d = {'velocity': {'y': 0.13}}
    _set_nested(d, 'velocity.y', 0.10)
    assert d['velocity']['y'] == 0.10


def test_set_nested_three_levels():
    d = {'Body2': {'velocity': {'y': 0.13}}}
    _set_nested(d, 'Body2.velocity.y', 0.99)
    assert d['Body2']['velocity']['y'] == 0.99


def test_expand_sweep_empty_returns_base():
    base = {'Body1': {'mass': 1}}
    result = _expand_sweep(base, {})
    assert len(result) == 1
    assert result[0][1] == {}


def test_expand_sweep_single_param():
    base = {'Body2': {'velocity': {'y': 0.13}}}
    values = [0.10, 0.13, 0.15]
    result = _expand_sweep(base, {'Body2.velocity.y': values})
    assert len(result) == 3
    assert result[0][1] == {'Body2.velocity.y': 0.10}
    assert result[1][1] == {'Body2.velocity.y': 0.13}
    assert result[2][1] == {'Body2.velocity.y': 0.15}


def test_expand_sweep_applies_values_to_config():
    base = {'Body2': {'velocity': {'y': 0.13}}}
    result = _expand_sweep(base, {'Body2.velocity.y': [0.10, 0.15]})
    assert result[0][0]['Body2']['velocity']['y'] == 0.10
    assert result[1][0]['Body2']['velocity']['y'] == 0.15


def test_expand_sweep_cartesian_product():
    base = {'Body2': {'velocity': {'y': 0.13}, 'mass': 0.123}}
    result = _expand_sweep(base, {
        'Body2.velocity.y': [0.10, 0.13],
        'Body2.mass': [0.10, 0.15],
    })
    # 2 velocity values x 2 mass values = 4 combinations
    assert len(result) == 4
    param_sets = [params for _, params in result]
    assert {'Body2.velocity.y': 0.10, 'Body2.mass': 0.10} in param_sets
    assert {'Body2.velocity.y': 0.10, 'Body2.mass': 0.15} in param_sets
    assert {'Body2.velocity.y': 0.13, 'Body2.mass': 0.10} in param_sets
    assert {'Body2.velocity.y': 0.13, 'Body2.mass': 0.15} in param_sets


def test_expand_sweep_does_not_mutate_base():
    base = {'Body2': {'velocity': {'y': 0.13}}}
    _expand_sweep(base, {'Body2.velocity.y': [0.10, 0.15]})
    assert base['Body2']['velocity']['y'] == 0.13
