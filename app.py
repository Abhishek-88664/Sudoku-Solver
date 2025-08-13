from flask import Flask, render_template, request, jsonify, send_from_directory, url_for
import os
import uuid
from werkzeug.utils import secure_filename
import time
from soduko import SudokuImageProcessor
import threading
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'sudoku_solver_secret_key_2024'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['RESULT_FOLDER'] = 'results'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create directories if they don't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULT_FOLDER'], exist_ok=True)
os.makedirs('static/temp', exist_ok=True)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff'}

# Store processing status
processing_status = {}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def process_sudoku_async(image_path, result_path, task_id):
    """Process Sudoku in background thread"""
    try:
        processing_status[task_id] = {
            'status': 'processing',
            'message': 'Initializing Sudoku solver...',
            'progress': 10
        }
        
        processor = SudokuImageProcessor()
        
        processing_status[task_id] = {
            'status': 'processing',
            'message': 'Preprocessing image...',
            'progress': 25
        }
        
        # Add some delay to show progress (in real app, these would be actual processing steps)
        time.sleep(1)
        
        processing_status[task_id] = {
            'status': 'processing',
            'message': 'Extracting numbers using OCR...',
            'progress': 50
        }
        
        time.sleep(1)
        
        processing_status[task_id] = {
            'status': 'processing',
            'message': 'Solving Sudoku puzzle...',
            'progress': 75
        }
        
        # Process the image
        result_file = processor.solve_from_image(image_path, result_path)
        
        if result_file:
            processing_status[task_id] = {
                'status': 'completed',
                'message': 'Sudoku solved successfully!',
                'progress': 100,
                'result_file': os.path.basename(result_file),
                'original_file': os.path.basename(image_path)
            }
        else:
            processing_status[task_id] = {
                'status': 'error',
                'message': 'Failed to solve the Sudoku puzzle. Please check if the image contains a valid Sudoku grid.',
                'progress': 0
            }
            
    except Exception as e:
        processing_status[task_id] = {
            'status': 'error',
            'message': f'Error processing image: {str(e)}',
            'progress': 0
        }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file selected'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        # Generate unique filename
        task_id = str(uuid.uuid4())
        filename = secure_filename(file.filename)
        file_extension = filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{task_id}.{file_extension}"
        
        # Save uploaded file
        upload_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(upload_path)
        
        # Set result path
        result_filename = f"{task_id}_solved.{file_extension}"
        result_path = os.path.join(app.config['RESULT_FOLDER'], result_filename)
        
        # Start processing in background
        thread = threading.Thread(target=process_sudoku_async, 
                                args=(upload_path, result_path, task_id))
        thread.start()
        
        return jsonify({
            'task_id': task_id,
            'message': 'File uploaded successfully. Processing started...'
        })
    else:
        return jsonify({'error': 'Invalid file type. Please upload an image file.'}), 400

@app.route('/status/<task_id>')
def get_status(task_id):
    if task_id in processing_status:
        return jsonify(processing_status[task_id])
    else:
        return jsonify({'error': 'Task not found'}), 404

@app.route('/result/<task_id>')
def show_result(task_id):
    if task_id in processing_status:
        status = processing_status[task_id]
        if status['status'] == 'completed':
            return render_template('result.html', 
                                 task_id=task_id,
                                 original_file=status['original_file'],
                                 result_file=status['result_file'])
        else:
            return render_template('error.html', 
                                 message=status.get('message', 'Processing not completed'))
    else:
        return render_template('error.html', message='Task not found')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/results/<filename>')
def result_file(filename):
    return send_from_directory(app.config['RESULT_FOLDER'], filename)

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(app.config['RESULT_FOLDER'], filename, as_attachment=True)

@app.route('/about')
def about():
    return render_template('about.html')

@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'File too large. Maximum size is 16MB.'}), 413

@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', message='Page not found'), 404

@app.errorhandler(500)
def internal_error(e):
    return render_template('error.html', message='Internal server error'), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 