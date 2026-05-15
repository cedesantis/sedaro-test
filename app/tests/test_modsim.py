import pytest
from modsim import propagate_position, propagate_velocity, propagate_mass, time_manager


def test_propagate_position_moves_along_velocity():
    position = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    velocity = {'x': 1.0, 'y': 0.0, 'z': 0.0}
    result = propagate_position(1.0, position, velocity)
    assert result['x'] == pytest.approx(1.0)
    assert result['y'] == pytest.approx(0.0)
    assert result['z'] == pytest.approx(0.0)


def test_propagate_position_scales_with_timestep():
    position = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    velocity = {'x': 2.0, 'y': 0.0, 'z': 0.0}
    assert propagate_position(0.5, position, velocity)['x'] == pytest.approx(1.0)
    assert propagate_position(1.0, position, velocity)['x'] == pytest.approx(2.0)


def test_propagate_position_does_not_mutate_inputs():
    position = {'x': 1.0, 'y': 2.0, 'z': 3.0}
    velocity = {'x': 1.0, 'y': 0.0, 'z': 0.0}
    propagate_position(1.0, position, velocity)
    assert position == {'x': 1.0, 'y': 2.0, 'z': 3.0}


def test_propagate_velocity_attracts_toward_other_body():
    # Body at origin, other body at (1, 0, 0) with mass 1
    # Gravitational pull should accelerate self in +x direction
    position = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    velocity = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    other_position = {'x': 1.0, 'y': 0.0, 'z': 0.0}
    result = propagate_velocity(0.1, position, velocity, other_position, 1.0)
    assert result['x'] > 0
    assert result['y'] == pytest.approx(0.0)
    assert result['z'] == pytest.approx(0.0)


def test_propagate_velocity_scales_with_mass():
    position = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    velocity = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    other_position = {'x': 1.0, 'y': 0.0, 'z': 0.0}
    result_low = propagate_velocity(1.0, position, velocity, other_position, 1.0)
    result_high = propagate_velocity(1.0, position, velocity, other_position, 2.0)
    assert result_high['x'] > result_low['x']


def test_propagate_mass_is_constant():
    assert propagate_mass(1.0) == 1.0
    assert propagate_mass(0.123) == pytest.approx(0.123)


def test_time_manager_advances_by_timestep():
    assert time_manager(0.0, 0.01) == pytest.approx(0.01)
    assert time_manager(1.5, 0.01) == pytest.approx(1.51)
