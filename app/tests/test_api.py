from unittest.mock import MagicMock, patch


def test_health(client):
    response = client.get('/')
    assert response.status_code == 200


def test_metrics_endpoint_exists(client):
    response = client.get('/metrics')
    assert response.status_code == 200
    assert b'simulation' in response.data


def test_get_simulation_empty(client):
    response = client.get('/simulation')
    assert response.status_code == 200


def test_simulate_returns_202_and_job_id(client):
    mock_task = MagicMock()
    mock_task.id = 'test-job-id'
    with patch('app.run_simulation') as mock_run:
        mock_run.delay.return_value = mock_task
        response = client.post('/simulation', json={
            'Body1': {
                'position': {'x': -0.73, 'y': 0, 'z': 0},
                'velocity': {'x': 0, 'y': -0.0015, 'z': 0},
                'mass': 1,
            },
            'Body2': {
                'position': {'x': 60.34, 'y': 0, 'z': 0},
                'velocity': {'x': 0, 'y': 0.13, 'z': 0},
                'mass': 0.123,
            },
        })
    assert response.status_code == 202
    assert response.json['job_id'] == 'test-job-id'


def test_simulation_status_pending(client):
    mock_result = MagicMock()
    mock_result.state = 'PENDING'
    with patch('app.AsyncResult', return_value=mock_result):
        response = client.get('/simulation/status/some-job-id')
    assert response.status_code == 200
    assert response.json['status'] == 'PENDING'


def test_campaign_status_not_found(client):
    response = client.get('/campaign/nonexistent-id/status')
    assert response.status_code == 404
