# Utility functions
import os
from PIL import Image
import hashlib

def load_image(path):
    # Load and validate image
    img = Image.open(path)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    return img

def save_image(img, path):
    # Save image with optimization
    img.save(path, 'PNG', optimize=True)

def get_file_size(path):
    # Get file size in bytes
    return os.path.getsize(path)

def hash_file(path):
    # Calculate SHA-256 hash of file
    sha256 = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            sha256.update(chunk)
    return sha256.hexdigest()

def format_size(size_bytes):
    # Format file size for display
    if size_bytes >= 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    elif size_bytes >= 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes} bytes"