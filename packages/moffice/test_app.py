import pytest
import json
from app import create_app
from config import Config

class TestConfig(Config):
    TESTING = True

@pytest.fixture
def client():
    app = create_app(TestConfig)
    app.testing = True
    with app.test_client() as client:
        with client.session_transaction() as sess:
            sess['csrf_token'] = 'test-csrf-token'
        yield client

def test_missing_csrf_token(client):
    response = client.post('/api/mword/generate', json={'html': '<p>Test</p>'})
    assert response.status_code == 403

def test_valid_csrf_and_word(client):
    headers = {'X-CSRFToken': 'test-csrf-token'}
    response = client.post('/api/mword/generate', json={'html': '<p>Hello</p>'}, headers=headers)
    assert response.status_code == 200

def test_mexcel_formula_injection(client):
    headers = {'X-CSRFToken': 'test-csrf-token'}
    payload = {'rows': [['=CMD()'], ['=SUM(1,2)']]}
    response = client.post('/api/mexcel/generate', json=payload, headers=headers)
    assert response.status_code == 400 # Should fail due to CMD()
