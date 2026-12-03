"""
Script d'indexation dans Qdrant
Usage: python scripts/index.py --data data/
"""
import sys
import gc
import argparse
import time
from pathlib import Path
import json
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings
from src.indexation.text_embedder import TextEmbedder
from src.indexation.image_embedder import MultilingualCLIPEmbedder
from src.indexation.vector_store import VectorStore


def _normalize_groups(raw_groups) -> list:
    if isinstance(raw_groups, list):
        return [str(g).strip() for g in raw_groups if str(g).strip()]
    return [g.strip() for g in str(raw_groups).split(';') if g.strip()]


def index_text_elements(data_dir: Path, vector_store: VectorStore, embedder: TextEmbedder):
    """Index les éléments textuels"""
    
    # Charger les éléments
    text_elements_path = data_dir / 'text_elements.json'
    
    if not text_elements_path.exists():
        print(f"⚠ Fichier non trouvé : {text_elements_path}")
        return
    
    with open(text_elements_path, 'r', encoding='utf-8') as f:
        elements = json.load(f)
    
    print(f"\n📝 Indexation de {len(elements)} éléments de texte...")
    
    # Créer la collection
    vector_store.create_collection(
        settings.QDRANT_COLLECTION_TEXT,
        embedder.get_dimension()
    )
    
    # Préparer les données
    texts = [elem['content'] for elem in elements]
    
    # Générer les embeddings par batches
    batch_size = 32
    all_embeddings = []
    
    for i in tqdm(range(0, len(texts), batch_size), desc="Embedding texte"):
        batch_texts = texts[i:i+batch_size]
        embeddings = embedder.encode(batch_texts)
        all_embeddings.append(embeddings)
    
    # Concaténer
    import numpy as np
    all_embeddings = np.vstack(all_embeddings)
    
    # Préparer les payloads (métadonnées)
    payloads = []
    ids = []
    
    for elem in elements:
        payload = {
            'element_uid': elem['element_uid'],
            'element_id': elem.get('element_id', ''),
            'document_id': elem['document_id'],
            'page': elem['page'],
            'element_type': elem['element_type'],
            'content': elem['content'][:500],  # Limiter la taille
            'equipement_id': elem.get('equipement_id', ''),
            'famille_equipement': elem['famille_equipement'],
            'groupes_acces': _normalize_groups(elem['groupes_acces']),
            'doc_version': elem['doc_version'],
            'storage_ref': elem.get('storage_ref', '')
        }
        
        payloads.append(payload)
        ids.append(elem['element_uid'])
    
    # Insérer dans Qdrant
    vector_store.upsert_points(
        settings.QDRANT_COLLECTION_TEXT,
        all_embeddings,
        payloads,
        ids
    )
    
    print(f"✓ {len(elements)} éléments de texte indexés")


def index_image_elements(data_dir: Path, vector_store: VectorStore, embedder: MultilingualCLIPEmbedder):
    """Index les éléments d'images"""
    
    # Charger les éléments
    image_elements_path = data_dir / 'image_elements.json'
    
    if not image_elements_path.exists():
        print(f"⚠ Fichier non trouvé : {image_elements_path}")
        return
    
    with open(image_elements_path, 'r', encoding='utf-8') as f:
        elements = json.load(f)
    
    print(f"\n🖼️ Indexation de {len(elements)} images...")
    
    # Créer la collection
    vector_store.create_collection(
        settings.QDRANT_COLLECTION_IMAGE,
        embedder.get_dimension()
    )
    
    # Générer les embeddings
    image_paths = [elem['image_path'] for elem in elements]
    
    all_embeddings = []
    batch_size = 16  # Plus petit pour les images
    
    for i in tqdm(range(0, len(image_paths), batch_size), desc="Embedding images"):
        batch_paths = image_paths[i:i+batch_size]
        embeddings = embedder.encode_images(batch_paths)
        all_embeddings.append(embeddings)
    
    # Concaténer
    import numpy as np
    all_embeddings = np.vstack(all_embeddings)
    
    # Préparer les payloads
    payloads = []
    ids = []
    
    for elem in elements:
        payload = {
            'element_uid': elem['element_uid'],
            'element_id': elem.get('element_id', ''),
            'document_id': elem['document_id'],
            'page': elem['page'],
            'element_type': elem['element_type'],
            'image_filename': elem['image_filename'],
            'image_path': elem['image_path'],
            'equipement_id': elem.get('equipement_id', ''),
            'famille_equipement': elem['famille_equipement'],
            'groupes_acces': _normalize_groups(elem['groupes_acces']),
            'doc_version': elem['doc_version'],
            'storage_ref': elem.get('storage_ref', elem['image_path'])
        }
        
        payloads.append(payload)
        ids.append(elem['element_uid'])
    
    # Insérer dans Qdrant
    vector_store.upsert_points(
        settings.QDRANT_COLLECTION_IMAGE,
        all_embeddings,
        payloads,
        ids
    )
    
    print(f"✓ {len(elements)} images indexées")


def main():
    parser = argparse.ArgumentParser(description='Indexation dans Qdrant')
    parser.add_argument('--data', type=str, default='data',
                       help='Dossier contenant les éléments à indexer')
    parser.add_argument('--text-model', type=str, default=settings.TEXT_EMBEDDING_MODEL,
                       help='Modèle d\'embedding texte')
    parser.add_argument('--image-model', type=str, default=settings.IMAGE_EMBEDDING_MODEL,
                       help='Modèle CLIP pour images')
    
    args = parser.parse_args()
    
    data_dir = Path(args.data)
    
    print("=" * 60)
    print("INDEXATION - MaintiDoc")
    print("=" * 60)
    
    total_start = time.time()
    
    # Connexion à Qdrant
    vector_store = VectorStore(
        host=settings.QDRANT_HOST,
        port=settings.QDRANT_PORT,
        in_memory=settings.QDRANT_IN_MEMORY,
        local_path=settings.QDRANT_LOCAL_PATH if not settings.QDRANT_IN_MEMORY else None
    )
    
    # Charger et indexer séquentiellement (évite la saturation RAM sur machine 8 Go)
    idx_start = time.time()
    print("\n📦 Chargement et indexation texte (BGE-M3)...")
    text_embedder = TextEmbedder(model_name=args.text_model)
    index_text_elements(data_dir, vector_store, text_embedder)
    del text_embedder
    gc.collect()

    print("\n📦 Chargement et indexation images (CLIP multilingue)...")
    image_embedder = MultilingualCLIPEmbedder(
        model_name=args.image_model,
        pretrained=settings.IMAGE_EMBEDDING_PRETRAINED
    )
    index_image_elements(data_dir, vector_store, image_embedder)
    del image_embedder
    gc.collect()

    indexing_seconds = round(time.time() - idx_start, 2)
    total_seconds = round(time.time() - total_start, 2)
    
    # Vérifier
    print("\n📊 Vérification des collections...")
    text_info = vector_store.get_collection_info(settings.QDRANT_COLLECTION_TEXT)
    image_info = vector_store.get_collection_info(settings.QDRANT_COLLECTION_IMAGE)
    
    print(f"  Texte: {text_info['points_count']} points")
    print(f"  Images: {image_info['points_count']} points")
    print(f"  Temps d'indexation : {indexing_seconds}s (total avec chargement : {total_seconds}s)")
    
    stats_path = data_dir / 'indexing_stats.json'
    with open(stats_path, 'w', encoding='utf-8') as f:
        json.dump({
            'text_model': args.text_model,
            'image_model': args.image_model,
            'image_pretrained': settings.IMAGE_EMBEDDING_PRETRAINED,
            'text_points': text_info['points_count'],
            'image_points': image_info['points_count'],
            'indexing_seconds': indexing_seconds,
            'total_seconds': total_seconds
        }, f, indent=2)
    
    print("\n✓ Indexation terminée !")


if __name__ == '__main__':
    main()
