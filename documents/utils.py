# documents/utils.py
import fitz  # PyMuPDF
import pytesseract
import cv2
import numpy as np
from PIL import Image

def preprocess_image(img):
    """Preprocess image for better OCR results"""
    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Apply threshold to get better contrast
    gray = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)[1]
    return gray

def ocr_image(img):
    """Extract text from image using OCR"""
    preprocessed = preprocess_image(img)
    text = pytesseract.image_to_string(preprocessed, lang="eng")
    return text

def extract_pdf_pages(pdf_path):
    """
    Extract text from PDF pages.
    Uses direct text extraction first, falls back to OCR if needed.
    """
    doc = fitz.open(pdf_path)
    pages_text = []

    for i, page in enumerate(doc, start=1):
        # Try to extract text directly
        text = page.get_text().strip()
        
        # If text is too short, likely a scanned PDF - use OCR
        if len(text) < 50:
            try:
                # Get page as image
                pix = page.get_pixmap(dpi=300)
                # Convert to numpy array
                img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
                    pix.height, pix.width, pix.n
                )
                # Convert RGBA to RGB if needed
                if pix.n == 4:
                    img = cv2.cvtColor(img, cv2.COLOR_RGBA2RGB)
                elif pix.n == 1:
                    img = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
                
                # Perform OCR
                text = ocr_image(img)
            except Exception as e:
                print(f"OCR error on page {i}: {e}")
                text = ""
        
        pages_text.append({
            'page_number': i,
            'text': text.strip()
        })
    
    doc.close()
    return pages_text