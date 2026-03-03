
# for Core steganography algorithms

import numpy as np
from PIL import Image
import hashlib

def calculate_capacity(image_path):
    # Calculate how many bytes can be hidden in image
    img = Image.open(image_path)
    width, height = img.size
    # Using LSB technique - 3 bits per pixel (RGB)
    return (width * height * 3) // 8

def encode_data(image, data, key):
    # Hide data in image using LSB steganography
    # Convert image to numpy array
    img_array = np.array(image)
    
    # Flatten the array
    flat = img_array.flatten()
    
    # Convert data to bits
    data_bits = []
    for byte in data:
        for i in range(8):
            data_bits.append((byte >> i) & 1)
    
    # Add length header (32 bits for data length)
    length_bits = []
    data_length = len(data)
    for i in range(32):
        length_bits.append((data_length >> i) & 1)
    
    all_bits = length_bits + data_bits
    
    # Check capacity
    if len(all_bits) > len(flat):
        raise ValueError("Data too large for image")
    
    # Encode bits in LSB
    for i, bit in enumerate(all_bits):
        flat[i] = (flat[i] & 0xFE) | bit
    
    # Reshape and return
    encoded_array = flat.reshape(img_array.shape)
    return Image.fromarray(encoded_array.astype('uint8'))

def decode_data(image, key):
    # Extract hidden data from image
    # Convert image to numpy array
    img_array = np.array(image)
    flat = img_array.flatten()
    
    # Read length header (first 32 bits)
    length = 0
    for i in range(32):
        bit = flat[i] & 1
        length |= (bit << i)
    
    if length > len(flat) // 8:
        return None
    
    # Read data bits
    data = bytearray()
    for byte_idx in range(length):
        byte = 0
        for bit_idx in range(8):
            bit_pos = 32 + (byte_idx * 8) + bit_idx
            bit = flat[bit_pos] & 1
            byte |= (bit << bit_idx)
        data.append(byte)
    
    return bytes(data)