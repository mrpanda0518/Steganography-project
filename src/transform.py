# Image transformation functions for additional security
import numpy as np
from PIL import Image
import hashlib
import secrets

def generate_key_from_password(password):
    # Generate a key from password
    return hashlib.sha256(password.encode()).digest()

def string_to_key(key_string):
    # Convert string key to bytes
    return bytes.fromhex(key_string)

def transform_image(image, key):
    # Apply transformation to image for security
    img_array = np.array(image)
    h, w, c = img_array.shape
    
    # Generate random permutation based on key
    np.random.seed(int.from_bytes(key[:4], 'big'))
    perm = np.random.permutation(h * w)
    
    # Flatten and permute
    flat = img_array.reshape(-1, c)
    transformed_flat = flat[perm]
    
    # Reshape back
    transformed_array = transformed_flat.reshape(h, w, c)
    
    # Generate random key for storage
    random_key = secrets.token_hex(32)
    
    return Image.fromarray(transformed_array.astype('uint8')), random_key

def reverse_transform(image, key, random_key):
    # Reverse the transformation
    img_array = np.array(image)
    h, w, c = img_array.shape
    
    # Use same seed to reconstruct permutation
    np.random.seed(int.from_bytes(key[:4], 'big'))
    perm = np.random.permutation(h * w)
    
    # Create inverse permutation
    inverse_perm = np.zeros_like(perm)
    inverse_perm[perm] = np.arange(len(perm))
    
    # Flatten and reverse permute
    flat = img_array.reshape(-1, c)
    original_flat = flat[inverse_perm]
    
    # Reshape back
    original_array = original_flat.reshape(h, w, c)
    
    return Image.fromarray(original_array.astype('uint8'))