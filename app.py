# Steganography App - Project Expo Version
from flask import Flask, render_template, request, jsonify, send_file, session
import secrets
import os
import tempfile
import base64
import uuid
import logging
from datetime import timedelta
from io import BytesIO
from pathlib import Path
from werkzeug.utils import secure_filename
from PIL import Image, ImageFile
import shutil

# Add src directory to path
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from src.main import encode_process, decode_process
from src.transform import reverse_transform, string_to_key
from database import store_by_key, get_by_key
from steganography import calculate_capacity

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Allow loading of truncated images
ImageFile.LOAD_TRUNCATED_IMAGES = True

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', secrets.token_hex(32))

# Configuration
app.config.update(
    MAX_CONTENT_LENGTH=100 * 1024 * 1024,  # 100MB max
    UPLOAD_FOLDER=Path('uploads'),
    SESSION_TYPE='filesystem',
    PERMANENT_SESSION_LIFETIME=timedelta(hours=1)
)

# Create upload directory
app.config['UPLOAD_FOLDER'].mkdir(exist_ok=True)

# Clean old uploads on startup
for item in app.config['UPLOAD_FOLDER'].glob('*'):
    if item.is_dir():
        shutil.rmtree(item, ignore_errors=True)

# Allowed extensions
ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp'}
FILE_TYPE_EXTENSIONS = {
    'document': ['.pdf', '.doc', '.docx', '.txt', '.rtf'],
    'audio': ['.mp3', '.wav', '.m4a', '.flac'],
    'image': ['.jpg', '.jpeg', '.png', '.gif', '.bmp'],
    'other': []
}

def get_file_type(data):
    #Detect file type from binary data
    if data.startswith(b'%PDF'):
        return 'application/pdf', '.pdf'
    elif data.startswith(b'\x89PNG'):
        return 'image/png', '.png'
    elif data.startswith(b'\xff\xd8'):
        return 'image/jpeg', '.jpg'
    elif data.startswith(b'GIF8'):
        return 'image/gif', '.gif'
    elif data.startswith(b'PK'):
        return 'application/zip', '.zip'
    else:
        try:
            data.decode('utf-8')
            return 'text/plain', '.txt'
        except:
            return 'application/octet-stream', '.bin'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/encode', methods=['GET', 'POST'])
def encode():
    if request.method == 'GET':
        return render_template('encode.html')
    
    temp_dir = None
    try:
        # Get form data
        cover_image = request.files['cover_image']
        password = request.form['password']
        file_type = request.form['file_type']
        
        # Validate
        if not all([cover_image, password, file_type]):
            return jsonify({'error': 'All fields are required'}), 400
        
        if len(password) < 4:
            return jsonify({'error': 'Password must be at least 4 characters'}), 400
        
        # Handle data input
        if file_type == 'text':
            text_content = request.form.get('text_content', '').strip()
            if not text_content:
                return jsonify({'error': 'Please enter text to hide'}), 400
            data_content = text_content.encode('utf-8')
            original_filename = 'secret.txt'
        else:
            data_file = request.files.get('data_file')
            if not data_file:
                return jsonify({'error': 'Please select a file'}), 400
            data_content = data_file.read()
            original_filename = secure_filename(data_file.filename)
        
        # Create session directory
        session_id = str(uuid.uuid4())
        temp_dir = app.config['UPLOAD_FOLDER'] / session_id
        temp_dir.mkdir(exist_ok=True)
        
        # Process cover image
        cover_img = Image.open(cover_image)
        if cover_img.mode != 'RGB':
            cover_img = cover_img.convert('RGB')
        
        cover_path = temp_dir / 'cover.png'
        cover_img.save(cover_path, 'PNG')
        
        # Save data
        data_path = temp_dir / 'data_file'
        with open(data_path, 'wb') as f:
            f.write(data_content)
        
        # Check capacity
        capacity = calculate_capacity(str(cover_path))
        if len(data_content) > capacity:
            return jsonify({
                'error': f'Data too large! Max: {capacity/1024:.1f}KB'
            }), 400
        
        # Encode
        transformed_path, key_path = encode_process(
            str(cover_path), str(data_path), password, str(temp_dir)
        )
        
        # Read results
        with open(transformed_path, 'rb') as f:
            transformed_data = f.read()
        
        with open(key_path, 'r') as f:
            random_key = f.read().strip()
        
        # Store in database
        store_by_key(random_key, transformed_data)
        
        # Clean up temp files
        shutil.rmtree(temp_dir, ignore_errors=True)
        
        # Return base64 for preview
        transformed_b64 = base64.b64encode(transformed_data).decode('utf-8')
        
        return jsonify({
            'success': True,
            'random_key': random_key,
            'transformed_image': transformed_b64,
            'message': 'Encoding successful!'
        })
        
    except Exception as e:
        logger.error(f"Encode error: {str(e)}")
        if temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)
        return jsonify({'error': str(e)}), 500

@app.route('/decode', methods=['GET', 'POST'])
def decode():
    if request.method == 'GET':
        return render_template('decode.html')
    
    temp_dir = None
    try:
        # Get form data
        transformed_image = request.files.get('transformed_image')
        random_key = request.form.get('random_key', '').strip()
        password = request.form.get('password', '').strip()
        
        if not all([transformed_image, random_key, password]):
            return jsonify({'error': 'All fields are required'}), 400
        
        # Verify key
        stored_data = get_by_key(random_key)
        if not stored_data:
            return jsonify({'error': 'Invalid key'}), 400
        
        # Verify image
        transformed_image.seek(0)
        uploaded_data = transformed_image.read()
        
        if uploaded_data != stored_data:
            return jsonify({'error': 'Image does not match key'}), 400
        
        # Create temp directory
        session_id = str(uuid.uuid4())
        temp_dir = app.config['UPLOAD_FOLDER'] / session_id
        temp_dir.mkdir(exist_ok=True)
        
        # Save files
        transformed_path = temp_dir / 'transformed.png'
        with open(transformed_path, 'wb') as f:
            f.write(uploaded_data)
        
        key_path = temp_dir / 'key.txt'
        with open(key_path, 'w') as f:
            f.write(random_key)
        
        # Decode
        output_dir = temp_dir / 'output'
        output_dir.mkdir(exist_ok=True)
        
        extracted_path = decode_process(
            str(transformed_path), str(key_path), password, str(output_dir)
        )
        
        if not extracted_path or not os.path.exists(extracted_path):
            return jsonify({'error': 'Wrong password!'}), 400
        
        # Read extracted data
        with open(extracted_path, 'rb') as f:
            extracted_data = f.read()
        
        # Detect file type
        mime_type, ext = get_file_type(extracted_data)
        
        # Clean up
        shutil.rmtree(temp_dir, ignore_errors=True)
        
        return send_file(
            BytesIO(extracted_data),
            as_attachment=True,
            download_name=f'extracted{ext}',
            mimetype=mime_type
        )
        
    except Exception as e:
        logger.error(f"Decode error: {str(e)}")
        if temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)
        return jsonify({'error': str(e)}), 500

@app.route('/check_capacity', methods=['POST'])
def check_capacity():
    try:
        image = request.files.get('cover_image')
        if not image:
            return jsonify({'error': 'No image'}), 400
        
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            img = Image.open(image)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            img.save(tmp.name, 'PNG')
            
            capacity = calculate_capacity(tmp.name)
            os.unlink(tmp.name)
            
            if capacity >= 1024 * 1024:
                text = f"{capacity/(1024*1024):.1f} MB"
            elif capacity >= 1024:
                text = f"{capacity/1024:.1f} KB"
            else:
                text = f"{capacity} bytes"
            
            return jsonify({
                'success': True,
                'capacity': capacity,
                'text': text
            })
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    # For project expo - run in debug mode for easy demonstration
    app.run(debug=True, host='0.0.0.0', port=5000)