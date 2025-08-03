import pytest
import json
from app.main import app
from app.models import url_store

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

@pytest.fixture(autouse=True)
def clear_store():
    """Clear the URL store before each test"""
    url_store._mappings.clear()
    yield

def test_health_check(client):
    response = client.get('/')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['service'] == 'URL Shortener API'

def test_api_health(client):
    response = client.get('/api/health')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'ok'
    assert data['message'] == 'URL Shortener API is running'

def test_shorten_url_success(client):
    """Test successful URL shortening"""
    response = client.post('/api/shorten', 
                          json={'url': 'https://www.example.com/very/long/url'})
    
    assert response.status_code == 201
    data = response.get_json()
    
    assert 'short_code' in data
    assert 'short_url' in data
    assert 'original_url' in data
    assert len(data['short_code']) == 6
    assert data['original_url'] == 'https://www.example.com/very/long/url'
    assert data['short_url'] == f"http://localhost:5000/{data['short_code']}"

def test_shorten_url_missing_url(client):
    """Test shortening with missing URL"""
    response = client.post('/api/shorten', json={})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data
    assert 'Missing' in data['error']

def test_shorten_url_invalid_url(client):
    """Test shortening with invalid URL"""
    response = client.post('/api/shorten', json={'url': 'not-a-url'})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data
    assert 'Invalid' in data['error']

def test_shorten_url_empty_url(client):
    """Test shortening with empty URL"""
    response = client.post('/api/shorten', json={'url': ''})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data

def test_redirect_success(client):
    """Test successful URL redirection"""
    # First create a short URL
    shorten_response = client.post('/api/shorten', 
                                 json={'url': 'https://www.example.com'})
    short_code = shorten_response.get_json()['short_code']
    
    # Then redirect to it
    response = client.get(f'/{short_code}', follow_redirects=False)
    assert response.status_code == 302
    assert response.location == 'https://www.example.com'

def test_redirect_not_found(client):
    """Test redirect with non-existent short code"""
    response = client.get('/nonexistent')
    assert response.status_code == 404
    data = response.get_json()
    assert 'error' in data
    assert 'not found' in data['error']

def test_stats_success(client):
    """Test getting analytics for a short code"""
    # First create a short URL
    shorten_response = client.post('/api/shorten', 
                                 json={'url': 'https://www.example.com'})
    short_code = shorten_response.get_json()['short_code']
    
    # Access the URL to increment clicks
    client.get(f'/{short_code}', follow_redirects=False)
    client.get(f'/{short_code}', follow_redirects=False)
    
    # Get stats
    response = client.get(f'/api/stats/{short_code}')
    assert response.status_code == 200
    data = response.get_json()
    
    assert data['url'] == 'https://www.example.com'
    assert data['clicks'] == 2
    assert data['short_code'] == short_code
    assert 'created_at' in data

def test_stats_not_found(client):
    """Test getting stats for non-existent short code"""
    response = client.get('/api/stats/nonexistent')
    assert response.status_code == 404
    data = response.get_json()
    assert 'error' in data
    assert 'not found' in data['error']

def test_url_normalization(client):
    """Test that URLs without scheme are normalized"""
    response = client.post('/api/shorten', 
                          json={'url': 'www.example.com'})
    
    assert response.status_code == 201
    data = response.get_json()
    assert data['original_url'] == 'https://www.example.com'

def test_multiple_short_urls(client):
    """Test that multiple short URLs can be created and are unique"""
    urls = [
        'https://www.example1.com',
        'https://www.example2.com',
        'https://www.example3.com'
    ]
    
    short_codes = []
    for url in urls:
        response = client.post('/api/shorten', json={'url': url})
        assert response.status_code == 201
        data = response.get_json()
        short_codes.append(data['short_code'])
    
    # Check that all short codes are unique
    assert len(set(short_codes)) == 3
    
    # Check that all mappings work correctly
    for i, short_code in enumerate(short_codes):
        response = client.get(f'/api/stats/{short_code}')
        assert response.status_code == 200
        data = response.get_json()
        assert data['url'] == urls[i]

def test_click_tracking(client):
    """Test that click counts are properly tracked"""
    # Create a short URL
    shorten_response = client.post('/api/shorten', 
                                 json={'url': 'https://www.example.com'})
    short_code = shorten_response.get_json()['short_code']
    
    # Check initial stats
    stats_response = client.get(f'/api/stats/{short_code}')
    initial_clicks = stats_response.get_json()['clicks']
    assert initial_clicks == 0
    
    # Access the URL multiple times
    for _ in range(3):
        client.get(f'/{short_code}', follow_redirects=False)
    
    # Check updated stats
    stats_response = client.get(f'/api/stats/{short_code}')
    final_clicks = stats_response.get_json()['clicks']
    assert final_clicks == 3