"""Extraction de texte et d'images des PDF avec PyMuPDF"""
import fitz  # PyMuPDF
from pathlib import Path
from typing import List, Dict, Tuple
from PIL import Image
import io


class PDFExtractor:
    """Extracteur de contenu PDF"""
    
    def __init__(self):
        self.supported_formats = ['.pdf']
    
    def has_text_layer(self, pdf_path: Path) -> bool:
        """Vérifie si le PDF a une couche de texte"""
        try:
            doc = fitz.open(pdf_path)
            for page in doc:
                text = page.get_text().strip()
                if text and len(text) > 50:  # Au moins 50 caractères
                    doc.close()
                    return True
            doc.close()
            return False
        except Exception as e:
            print(f"Erreur lors de la vérification de la couche texte: {e}")
            return False
    
    def extract_text(self, pdf_path: Path) -> List[Dict]:
        """
        Extrait le texte page par page
        
        Returns:
            List of dicts with 'page', 'text', 'blocks'
        """
        pages_data = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Texte brut
                text = page.get_text()
                
                # Blocs de texte avec positions
                blocks = page.get_text("blocks")
                
                pages_data.append({
                    'page': page_num + 1,  # Pages 1-indexed
                    'text': text,
                    'blocks': blocks,
                    'width': page.rect.width,
                    'height': page.rect.height
                })
            
            doc.close()
            
        except Exception as e:
            print(f"Erreur lors de l'extraction du texte de {pdf_path}: {e}")
        
        return pages_data
    
    def extract_images(self, pdf_path: Path, output_dir: Path) -> List[Dict]:
        """
        Extrait les images du PDF
        
        Returns:
            List of dicts with image info
        """
        images_data = []
        output_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            doc = fitz.open(pdf_path)
            doc_id = pdf_path.stem
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                image_list = page.get_images()
                
                for img_index, img_info in enumerate(image_list):
                    xref = img_info[0]
                    
                    try:
                        base_image = doc.extract_image(xref)
                        image_bytes = base_image["image"]
                        image_ext = base_image["ext"]
                        
                        # Sauvegarder l'image
                        image_filename = f"{doc_id}_p{page_num + 1}_img{img_index + 1}.{image_ext}"
                        image_path = output_dir / image_filename
                        
                        with open(image_path, "wb") as img_file:
                            img_file.write(image_bytes)
                        
                        # Ouvrir avec PIL pour obtenir les dimensions
                        pil_image = Image.open(io.BytesIO(image_bytes))
                        width, height = pil_image.size
                        
                        images_data.append({
                            'page': page_num + 1,
                            'image_index': img_index + 1,
                            'filename': image_filename,
                            'path': str(image_path),
                            'width': width,
                            'height': height,
                            'format': image_ext
                        })
                        
                    except Exception as e:
                        print(f"Erreur lors de l'extraction de l'image {img_index} page {page_num + 1}: {e}")
            
            doc.close()
            
        except Exception as e:
            print(f"Erreur lors de l'extraction des images de {pdf_path}: {e}")
        
        return images_data
    
    def extract_tables(self, pdf_path: Path) -> List[Dict]:
        """
        Détecte et extrait les tableaux (basique - par détection de lignes)
        
        Returns:
            List of dicts with table info
        """
        tables_data = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Chercher les motifs de tableaux dans le texte
                # (Cette méthode est simplifiée - pour une meilleure détection, utiliser pdfplumber)
                text = page.get_text()
                
                # Heuristique simple : chercher des lignes avec des | ou des tabs répétés
                lines = text.split('\n')
                potential_tables = []
                current_table = []
                
                for line in lines:
                    if '|' in line or line.count('\t') > 2:
                        current_table.append(line)
                    else:
                        if len(current_table) > 2:  # Au moins 3 lignes = tableau potentiel
                            potential_tables.append('\n'.join(current_table))
                        current_table = []
                
                if len(current_table) > 2:
                    potential_tables.append('\n'.join(current_table))
                
                for table_index, table_text in enumerate(potential_tables):
                    tables_data.append({
                        'page': page_num + 1,
                        'table_index': table_index + 1,
                        'content': table_text
                    })
            
            doc.close()
            
        except Exception as e:
            print(f"Erreur lors de l'extraction des tableaux de {pdf_path}: {e}")
        
        return tables_data
    
    def extract_all(self, pdf_path: Path, output_dir: Path) -> Dict:
        """
        Extrait tout le contenu du PDF
        
        Returns:
            Dict with 'text', 'images', 'tables', 'has_text_layer'
        """
        return {
            'has_text_layer': self.has_text_layer(pdf_path),
            'text': self.extract_text(pdf_path),
            'images': self.extract_images(pdf_path, output_dir),
            'tables': self.extract_tables(pdf_path)
        }
