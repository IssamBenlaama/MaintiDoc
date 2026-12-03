# -*- coding: utf-8 -*-
"""
Script d'ingestion principal
Usage: python scripts/ingest.py --corpus Corpus/
"""
import sys
import argparse
from pathlib import Path
import pandas as pd
import json
from datetime import datetime
import os

# Force UTF-8 output on Windows
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Ajouter le dossier parent au path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings
from src.ingestion.pdf_extractor import PDFExtractor
from src.ingestion.ocr_processor import OCRProcessor
from src.ingestion.chunker import DocumentChunker


def load_inventory(corpus_dir: Path) -> pd.DataFrame:
    """Charge l'inventaire des documents"""
    inventory_path = corpus_dir / "inventaire.csv"
    
    if not inventory_path.exists():
        raise FileNotFoundError(f"Inventaire non trouvé : {inventory_path}")
    
    df = pd.read_csv(inventory_path)
    print(f"✓ Inventaire chargé : {len(df)} documents")
    return df


def ingest_document(doc_row: pd.Series, corpus_dir: Path, output_dir: Path, 
                   extractor: PDFExtractor, ocr: OCRProcessor, chunker: DocumentChunker) -> dict:
    """
    Ingère un document complet
    
    Returns:
        Dict avec les éléments indexables
    """
    document_id = doc_row['document_id']
    famille = doc_row['famille_equipement']
    source_format = doc_row['format']
    equipement_id = str(doc_row.get('equipement_id', ''))
    raw_groups = str(doc_row['groupe_acces'])
    groupes_list = [g.strip() for g in raw_groups.split(';') if g.strip()]
    
    # Chemin du fichier depuis l'inventaire
    rel_file = doc_row.get('fichier')
    if isinstance(rel_file, str) and rel_file.strip():
        source_path = corpus_dir / rel_file.strip()
    elif famille == 'capteurs_suivi':
        source_path = corpus_dir / 'documents' / 'famille_1' / f"{document_id}.pdf"
    else:
        source_path = corpus_dir / 'documents' / 'famille_2' / f"{document_id}.pdf"
    
    if not source_path.exists():
        print(f"  ⚠ Fichier non trouvé : {source_path}")
        return None
    
    # Cas des images de référence autonomes (5 photos du corpus)
    if source_format == 'image' or source_path.suffix.lower() in ['.jpg', '.jpeg', '.png']:
        from PIL import Image
        with Image.open(source_path) as im:
            width, height = im.size
        print(f"\n🖼️ {document_id} (image de référence)")
        image_elem = {
            'element_uid': f"{document_id}#p1#img_1",
            'document_id': document_id,
            'page': 1,
            'element_id': 'img_1',
            'element_type': 'photo',
            'image_path': str(source_path),
            'image_filename': source_path.name,
            'width': width,
            'height': height,
            'doc_version': str(doc_row.get('version', 'v1.0')),
            'equipement_id': equipement_id,
            'famille_equipement': famille,
            'groupes_acces': groupes_list,
            'source_format': 'image',
            'storage_ref': str(source_path)
        }
        print(f"  ✓ 1 image de référence indexable")
        return {
            'document_id': document_id,
            'text_elements': [],
            'image_elements': [image_elem],
            'has_ocr': False
        }
    
    pdf_path = source_path
    print(f"\n📄 {document_id} ({source_format})")
    
    # Créer dossier de sortie pour les images
    images_output = output_dir / 'images' / document_id
    images_output.mkdir(parents=True, exist_ok=True)
    
    # Extraction
    extracted = extractor.extract_all(pdf_path, images_output)
    
    # OCR si nécessaire
    if source_format == 'pdf_scanne' or not extracted['has_text_layer']:
        print(f"  🔍 OCR nécessaire...")
        ocr_results = ocr.process_pdf(pdf_path)
        
        # Remplacer le texte par l'OCR
        for i, page_data in enumerate(extracted['text']):
            if i < len(ocr_results):
                page_data['text'] = ocr_results[i]['text']
                page_data['ocr_applied'] = True
    
    # Découpage en éléments
    text_elements = chunker.chunk_document(extracted['text'], document_id)
    
    # Ajouter métadonnées de l'inventaire
    for element in text_elements:
        element['doc_version'] = str(doc_row.get('version', 'v1.0'))
        element['equipement_id'] = equipement_id
        element['famille_equipement'] = famille
        element['groupes_acces'] = groupes_list
        element['source_format'] = source_format
        element['storage_ref'] = str(pdf_path)
    
    # Traiter les images extraites
    image_elements = []
    for img_data in extracted['images']:
        element_id = f"{document_id}#p{img_data['page']}#img_{img_data['image_index']}"
        
        image_elements.append({
            'element_uid': element_id,
            'document_id': document_id,
            'page': img_data['page'],
            'element_id': f"img_{img_data['image_index']}",
            'element_type': 'figure',
            'image_path': img_data['path'],
            'image_filename': img_data['filename'],
            'width': img_data['width'],
            'height': img_data['height'],
            'doc_version': str(doc_row.get('version', 'v1.0')),
            'equipement_id': equipement_id,
            'famille_equipement': famille,
            'groupes_acces': groupes_list,
            'source_format': 'image',
            'storage_ref': img_data['path']
        })
    
    print(f"  ✓ {len(text_elements)} passages de texte")
    print(f"  ✓ {len(image_elements)} images extraites")
    
    return {
        'document_id': document_id,
        'text_elements': text_elements,
        'image_elements': image_elements,
        'has_ocr': source_format == 'pdf_scanne' or not extracted['has_text_layer']
    }


def main():
    parser = argparse.ArgumentParser(description='Ingestion des documents MaintiDoc')
    parser.add_argument('--corpus', type=str, default='Corpus', 
                       help='Chemin vers le dossier corpus')
    parser.add_argument('--output', type=str, default='data',
                       help='Dossier de sortie')
    parser.add_argument('--ocr-engine', type=str, default='rapidocr',
                       choices=['tesseract', 'easyocr', 'rapidocr'],
                       help='Moteur OCR à utiliser')
    
    args = parser.parse_args()
    
    corpus_dir = Path(args.corpus)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 60)
    print("INGESTION DES DOCUMENTS - MaintiDoc")
    print("=" * 60)
    
    # Charger l'inventaire
    inventory = load_inventory(corpus_dir)
    
    # Initialiser les composants
    extractor = PDFExtractor()
    ocr = OCRProcessor(engine=args.ocr_engine, lang='fra')
    chunker = DocumentChunker(chunk_size=512, overlap=50)
    
    # Traiter chaque document
    all_text_elements = []
    all_image_elements = []
    stats = {
        'total_documents': len(inventory),
        'processed': 0,
        'failed': 0,
        'with_ocr': 0,
        'total_text_elements': 0,
        'total_image_elements': 0
    }
    
    for idx, row in inventory.iterrows():
        try:
            result = ingest_document(row, corpus_dir, output_dir, extractor, ocr, chunker)
            
            if result:
                all_text_elements.extend(result['text_elements'])
                all_image_elements.extend(result['image_elements'])
                stats['processed'] += 1
                if result['has_ocr']:
                    stats['with_ocr'] += 1
            else:
                stats['failed'] += 1
                
        except Exception as e:
            print(f"  ❌ Erreur : {e}")
            stats['failed'] += 1
    
    stats['total_text_elements'] = len(all_text_elements)
    stats['total_image_elements'] = len(all_image_elements)
    
    # Sauvegarder les éléments
    text_elements_path = output_dir / 'text_elements.json'
    image_elements_path = output_dir / 'image_elements.json'
    
    with open(text_elements_path, 'w', encoding='utf-8') as f:
        json.dump(all_text_elements, f, ensure_ascii=False, indent=2)
    
    with open(image_elements_path, 'w', encoding='utf-8') as f:
        json.dump(all_image_elements, f, ensure_ascii=False, indent=2)
    
    # Sauvegarder les stats
    stats_path = output_dir / 'ingestion_stats.json'
    stats['timestamp'] = datetime.now().isoformat()
    stats['ocr_engine'] = args.ocr_engine
    
    with open(stats_path, 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2)
    
    # Résumé
    print("\n" + "=" * 60)
    print("RÉSUMÉ DE L'INGESTION")
    print("=" * 60)
    print(f"Documents traités : {stats['processed']}/{stats['total_documents']}")
    print(f"Documents avec OCR : {stats['with_ocr']}")
    print(f"Éléments de texte : {stats['total_text_elements']}")
    print(f"Éléments d'images : {stats['total_image_elements']}")
    print(f"\n✓ Éléments sauvegardés dans {output_dir}/")
    

if __name__ == '__main__':
    main()
