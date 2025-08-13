#!/usr/bin/env python3
"""
Run script for Sudoku Image Solver Web Application
"""

import os
import sys
from app import app

def main():
    print("=" * 60)
    print("🧩 Sudoku Image Solver Web Application")
    print("=" * 60)
    print("Starting the web server...")
    print()
    
    # Check if required dependencies are available
    try:
        import cv2
        import pytesseract
        from flask import Flask
        print("✅ All dependencies found")
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        print("Also make sure Tesseract OCR is installed on your system")
        return
    
    # Check if Tesseract is available
    try:
        pytesseract.get_tesseract_version()
        print("✅ Tesseract OCR is available")
    except Exception:
        print("⚠️  Warning: Tesseract OCR may not be properly installed")
        print("   Please install Tesseract OCR for the system to work properly")
        print("   macOS: brew install tesseract")
        print("   Ubuntu: sudo apt-get install tesseract-ocr")
        print("   Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki")
    
    print()
    print("📂 Creating necessary directories...")
    
    # Create required directories
    os.makedirs('uploads', exist_ok=True)
    os.makedirs('results', exist_ok=True)
    os.makedirs('static/temp', exist_ok=True)
    
    print("✅ Directories created")
    print()
    
    # Start the Flask application
    print("🚀 Starting Flask web server...")
    print("📱 Application will be available at:")
    print("   • Local:    http://localhost:5000")
    print("   • Network:  http://0.0.0.0:5000")
    print()
    print("💡 Tips:")
    print("   • Press Ctrl+C to stop the server")
    print("   • Make sure port 5000 is available")
    print("   • For best results, use high-contrast Sudoku images")
    print()
    print("🔧 Recent Improvements:")
    print("   • Enhanced OCR for better number recognition")
    print("   • Fixed common misreading of 9 as 'g' or 'q'")
    print("   • Added shape analysis to distinguish 6 and 9")
    print("   • NEW: Fixed 5 vs 9 confusion with advanced shape analysis")
    print("   • Multiple OCR configurations for higher accuracy")
    print("   • Conservative character mapping to prevent false positives")
    print()
    print("🎯 Ready to solve Sudoku puzzles!")
    print("=" * 60)
    
    try:
        app.run(
            debug=True,
            host='0.0.0.0',
            port=5000,
            threaded=True
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        print("Please check if port 5000 is available")

if __name__ == "__main__":
    main() 