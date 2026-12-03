"""OCR processing pour documents scannés"""
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    
try:
    from rapidocr_onnxruntime import RapidOCR
    RAPIDOCR_AVAILABLE = True
except ImportError:
    RAPIDOCR_AVAILABLE = False

import easyocr
from PIL import Image
import fitz  # PyMuPDF
from pathlib import Path
from typing import List, Dict, Optional
import numpy as np
import time


class OCRProcessor:
    """Processeur OCR avec support de plusieurs moteurs"""
    
    def __init__(self, engine: str = "tesseract", lang: str = "fra"):
        """
        Args:
            engine: 'tesseract', 'easyocr' ou 'rapidocr'
            lang: code langue ('fra' pour français)
        """
        self.engine = engine
        self.lang = lang
        self.reader = None
        self.rapid_ocr = None
        
        if engine == "easyocr":
            # Initialiser EasyOCR (télécharge le modèle au premier usage)
            self.reader = easyocr.Reader(['fr', 'en'])
        elif engine == "rapidocr":
            if not RAPIDOCR_AVAILABLE:
                raise ImportError("rapidocr-onnxruntime non disponible.")
            self.rapid_ocr = RapidOCR()
    
    def ocr_with_tesseract(self, image: Image.Image) -> str:
        """
        OCR avec Tesseract
        
        Args:
            image: PIL Image
        
        Returns:
            Texte extrait
        """
        if not TESSERACT_AVAILABLE:
            raise ImportError("Tesseract non disponible. Utilisez engine='easyocr'")
            
        try:
            # Configuration Tesseract pour le français
            config = '--oem 3 --psm 6'  # OEM 3 = LSTM, PSM 6 = assume uniform block
            text = pytesseract.image_to_string(
                image,
                lang='fra+eng',  # Français + anglais
                config=config
            )
            return text.strip()
        except Exception as e:
            print(f"Erreur Tesseract OCR: {e}")
            return ""
    
    def ocr_with_easyocr(self, image: Image.Image) -> str:
        """
        OCR avec EasyOCR
        
        Args:
            image: PIL Image
        
        Returns:
            Texte extrait
        """
        try:
            # Convertir PIL Image en numpy array
            img_array = np.array(image)
            
            # Lecture
            results = self.reader.readtext(img_array)
            
            # Extraire le texte
            text = ' '.join([result[1] for result in results])
            return text.strip()
        except Exception as e:
            print(f"Erreur EasyOCR: {e}")
            return ""

    def ocr_with_rapidocr(self, image: Image.Image) -> str:
        """OCR avec RapidOCR (ONNX Runtime)"""
        if not RAPIDOCR_AVAILABLE or self.rapid_ocr is None:
            raise ImportError("RapidOCR non disponible.")
        try:
            img_array = np.array(image.convert("RGB"))
            results, _ = self.rapid_ocr(img_array)
            if not results:
                return ""
            return " ".join([r[1] for r in results]).strip()
        except Exception as e:
            print(f"Erreur RapidOCR: {e}")
            return ""
    
    def process_pdf(self, pdf_path: Path) -> List[Dict]:
        """
        Applique l'OCR sur un PDF scanné
        
        Args:
            pdf_path: Chemin vers le PDF
        
        Returns:
            Liste de dicts avec page et texte OCR
        """
        ocr_results = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Convertir page en image haute résolution
                zoom = 2  # Zoom pour meilleure qualité OCR
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                
                # Convertir en PIL Image
                img_data = pix.tobytes("png")
                from io import BytesIO
                image = Image.open(BytesIO(img_data))
                
                # Appliquer OCR selon le moteur choisi
                start_time = time.time()
                
                if self.engine == "tesseract":
                    text = self.ocr_with_tesseract(image)
                elif self.engine == "rapidocr":
                    text = self.ocr_with_rapidocr(image)
                else:  # easyocr
                    text = self.ocr_with_easyocr(image)
                
                ocr_time = time.time() - start_time
                
                ocr_results.append({
                    'page': page_num + 1,
                    'text': text,
                    'engine': self.engine,
                    'processing_time': ocr_time,
                    'char_count': len(text)
                })
                
                print(f"  Page {page_num + 1}: {len(text)} caractères extraits ({ocr_time:.2f}s)")
            
            doc.close()
            
        except Exception as e:
            print(f"Erreur lors du traitement OCR de {pdf_path}: {e}")
        
        return ocr_results
    
    def benchmark_engines(self, pdf_path: Path) -> Dict:
        """
        Compare Tesseract et EasyOCR sur le même document
        
        Returns:
            Dict avec résultats comparatifs
        """
        print(f"\n=== Benchmarking OCR sur {pdf_path.name} ===\n")
        
        results = {
            'document': pdf_path.name,
            'tesseract': {},
            'easyocr': {}
        }
        
        # Test Tesseract
        print("Test Tesseract...")
        self.engine = "tesseract"
        start = time.time()
        tesseract_results = self.process_pdf(pdf_path)
        tesseract_time = time.time() - start
        
        tesseract_chars = sum(r['char_count'] for r in tesseract_results)
        
        results['tesseract'] = {
            'total_time': tesseract_time,
            'total_chars': tesseract_chars,
            'pages': len(tesseract_results),
            'avg_time_per_page': tesseract_time / len(tesseract_results) if tesseract_results else 0
        }
        
        # Test EasyOCR
        print("\nTest EasyOCR...")
        self.engine = "easyocr"
        self.reader = easyocr.Reader(['fr', 'en'])
        start = time.time()
        easyocr_results = self.process_pdf(pdf_path)
        easyocr_time = time.time() - start
        
        easyocr_chars = sum(r['char_count'] for r in easyocr_results)
        
        results['easyocr'] = {
            'total_time': easyocr_time,
            'total_chars': easyocr_chars,
            'pages': len(easyocr_results),
            'avg_time_per_page': easyocr_time / len(easyocr_results) if easyocr_results else 0
        }
        
        print(f"\n--- Résultats ---")
        print(f"Tesseract: {tesseract_chars} chars en {tesseract_time:.2f}s")
        print(f"EasyOCR:   {easyocr_chars} chars en {easyocr_time:.2f}s")
        
        return results
