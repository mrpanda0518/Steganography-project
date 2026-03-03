# Simplepython src\database.py
import time
from datetime import datetime, timedelta

# In-memory storage (for demo purposes)
# In production, use Redis or a real database
_storage = {}
_expiry = {}

def store_by_key(key, data, expiry_hours=24):
    # Store data with key and expiry
    _storage[key] = data
    _expiry[key] = datetime.now() + timedelta(hours=expiry_hours)
    return True

def get_by_key(key):
    # Retrieve data by key if not expired
    if key not in _storage:
        return None
    
    # Check expiry
    if datetime.now() > _expiry[key]:
        # Remove expired entry
        del _storage[key]
        del _expiry[key]
        return None
    
    return _storage[key]

def cleanup_expired():
    # Remove expired entries
    now = datetime.now()
    expired = [k for k, v in _expiry.items() if now > v]
    for k in expired:
        del _storage[k]
        del _expiry[k]