from flask import Flask, jsonify, request, redirect, url_for
from datetime import datetime
import time

from .models import url_store
from .utils import generate_short_code, is_valid_url, normalize_url

app = Flask(__name__)

@app.route('/')
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "URL Shortener API"
    })

@app.route('/api/health')
def api_health():
    return jsonify({
        "status": "ok",
        "message": "URL Shortener API is running"
    })

@app.route('/api/shorten', methods=['POST'])
def shorten_url():
    """Create a short URL from a long URL"""
    try:
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({
                "error": "Missing 'url' field in request body"
            }), 400
        
        original_url = data['url'].strip()
        
        # Validate URL
        if not is_valid_url(original_url):
            return jsonify({
                "error": "Invalid URL provided"
            }), 400
        
        # Normalize URL
        normalized_url = normalize_url(original_url)
        
        # Generate short code
        short_code = generate_short_code()
        
        # Store the mapping
        mapping = url_store.add_mapping(short_code, normalized_url)
        
        # Create short URL
        short_url = f"http://localhost:5000/{short_code}"
        
        return jsonify({
            "short_code": short_code,
            "short_url": short_url,
            "original_url": normalized_url
        }), 201
        
    except Exception as e:
        return jsonify({
            "error": "Internal server error"
        }), 500

@app.route('/<short_code>')
def redirect_to_url(short_code):
    """Redirect to the original URL using the short code"""
    try:
        # Get the mapping
        mapping = url_store.get_mapping(short_code)
        
        if not mapping:
            return jsonify({
                "error": "Short code not found"
            }), 404
        
        # Increment click count
        url_store.increment_clicks(short_code)
        
        # Redirect to original URL
        return redirect(mapping.original_url, code=302)
        
    except Exception as e:
        return jsonify({
            "error": "Internal server error"
        }), 500

@app.route('/api/stats/<short_code>')
def get_stats(short_code):
    """Get analytics for a short code"""
    try:
        # Get the mapping
        mapping = url_store.get_mapping(short_code)
        
        if not mapping:
            return jsonify({
                "error": "Short code not found"
            }), 404
        
        # Convert timestamp to ISO format
        created_at = datetime.fromtimestamp(mapping.created_at).isoformat()
        
        return jsonify({
            "url": mapping.original_url,
            "clicks": mapping.clicks,
            "created_at": created_at,
            "short_code": mapping.short_code
        })
        
    except Exception as e:
        return jsonify({
            "error": "Internal server error"
        }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)