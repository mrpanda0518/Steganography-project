# Main processing module for steganography operations

import os
from steganography import encode_data, decode_data
from transform import transform_image, reverse_transform, generate_key_from_password
from .utils import save_image, load_image, get_file_size

def encode_process(cover_path, data_path, password, output_dir):
    # Main encoding process
    # Generate key from password
    key = generate_key_from_password(password)
    
    # Load cover image
    cover_img = load_image(cover_path)
    
    # Read data to hide
    with open(data_path, 'rb') as f:
        data = f.read()
    
    # Encode data into image
    encoded_img = encode_data(cover_img, data, key)
    
    # Transform the image
    transformed_img, random_key = transform_image(encoded_img, key)
    
    # Save transformed image
    transformed_path = os.path.join(output_dir, 'transformed.png')
    save_image(transformed_img, transformed_path)
    
    # Save random key
    key_path = os.path.join(output_dir, 'key.txt')
    with open(key_path, 'w') as f:
        f.write(random_key)
    
    return transformed_path, key_path

def decode_process(transformed_path, key_path, password, output_dir):

    # Main decoding process
    # Read random key
    with open(key_path, 'r') as f:
        random_key = f.read().strip()
    
    # Generate key from password
    key = generate_key_from_password(password)
    
    # Load transformed image
    transformed_img = load_image(transformed_path)
    
    # Reverse transform to get encoded image
    encoded_img = reverse_transform(transformed_img, key, random_key)
    
    # Decode data from image
    extracted_data = decode_data(encoded_img, key)
    
    if not extracted_data:
        return None
    
    # Save extracted data
    output_path = os.path.join(output_dir, 'extracted_data')
    with open(output_path, 'wb') as f:
        f.write(extracted_data)
    
    return output_path