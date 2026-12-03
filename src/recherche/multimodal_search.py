"""Recherche multimodale avec fusion RRF"""
from typing import List, Dict, Optional
import numpy as np
from pathlib import Path

from src.indexation.text_embedder import TextEmbedder
from src.indexation.image_embedder import MultilingualCLIPEmbedder
from src.indexation.vector_store import VectorStore
from src.config import settings


class MultimodalSearch:
    """Recherche multimodale texte + images avec fusion RRF"""
    
    def __init__(self, text_embedder: TextEmbedder, 
                 image_embedder: MultilingualCLIPEmbedder,
                 vector_store: VectorStore):
        """
        Args:
            text_embedder: Embedder de texte
            image_embedder: Embedder d'images
            vector_store: Store vectoriel Qdrant
        """
        self.text_embedder = text_embedder
        self.image_embedder = image_embedder
        self.vector_store = vector_store
    
    def reciprocal_rank_fusion(
        self,
        rankings: List[List[Dict]],
        k: int = 60,
        weights: Optional[List[float]] = None,
    ) -> List[Dict]:
        """
        Fusionne plusieurs classements avec Reciprocal Rank Fusion (RRF)
        
        Args:
            rankings: Liste de listes de résultats (chaque liste est un classement)
            k: Paramètre RRF (60 par défaut)
            weights: Poids optionnels par classement
        
        Returns:
            Liste fusionnée et reclassée
        """
        if weights is None:
            weights = [1.0] * len(rankings)

        # Calculer les scores RRF
        rrf_scores = {}
        
        for ranking, weight in zip(rankings, weights):
            for rank, result in enumerate(ranking, start=1):
                doc_id = result.get('payload', {}).get('element_uid', result['id'])
                
                # Score RRF : weight / (k + rank)
                score = weight / (k + rank)
                
                if doc_id not in rrf_scores:
                    rrf_scores[doc_id] = {
                        'score': 0.0,
                        'result': result
                    }
                
                rrf_scores[doc_id]['score'] += score
        
        # Trier par score RRF décroissant
        sorted_results = sorted(
            rrf_scores.values(),
            key=lambda x: x['score'],
            reverse=True
        )
        
        # Formater les résultats
        final_results = []
        for item in sorted_results:
            result = item['result'].copy()
            result['rrf_score'] = item['score']
            final_results.append(result)
        
        return final_results
    
    def search_text_only(self, query: str, groupes_acces: List[str], 
                        limit: int = 10) -> List[Dict]:
        """
        Recherche textuelle uniquement
        
        Args:
            query: Question en texte
            groupes_acces: Groupes d'accès de l'utilisateur
            limit: Nombre de résultats
        
        Returns:
            Résultats classés
        """
        # Encoder la query
        query_vector = self.text_embedder.encode_queries(query)[0]
        
        # Rechercher avec filtre d'accès
        results = self.vector_store.search(
            collection_name=settings.QDRANT_COLLECTION_TEXT,
            query_vector=query_vector,
            limit=limit,
            filters={'groupes_acces': groupes_acces}
        )
        
        return results
    
    def search_image_by_text(self, query: str, groupes_acces: List[str],
                            limit: int = 10) -> List[Dict]:
        """
        Recherche d'images par texte (texte -> image avec CLIP)
        
        Args:
            query: Question en texte
            groupes_acces: Groupes d'accès de l'utilisateur
            limit: Nombre de résultats
        
        Returns:
            Résultats d'images
        """
        # Encoder la query avec CLIP (texte)
        query_vector = self.image_embedder.encode_text(query)[0]
        
        # Rechercher dans la collection d'images
        results = self.vector_store.search(
            collection_name=settings.QDRANT_COLLECTION_IMAGE,
            query_vector=query_vector,
            limit=limit,
            filters={'groupes_acces': groupes_acces}
        )
        
        return results
    
    def search_image_by_image(self, image_path: Path, groupes_acces: List[str],
                             limit: int = 10) -> List[Dict]:
        """
        Recherche d'images similaires par image (image -> image)
        
        Args:
            image_path: Chemin de l'image de requête
            groupes_acces: Groupes d'accès de l'utilisateur
            limit: Nombre de résultats
        
        Returns:
            Images similaires
        """
        # Encoder l'image de requête
        query_vector = self.image_embedder.encode_images([image_path])[0]
        
        # Rechercher
        results = self.vector_store.search(
            collection_name=settings.QDRANT_COLLECTION_IMAGE,
            query_vector=query_vector,
            limit=limit,
            filters={'groupes_acces': groupes_acces}
        )
        
        return results
    
    def search_multimodal(self, query: str, image_path: Optional[Path],
                         groupes_acces: List[str], limit: int = 5,
                         text_only: bool = False, image_only: bool = False) -> List[Dict]:
        """
        Recherche multimodale avec fusion RRF
        
        Args:
            query: Question en texte
            image_path: Chemin d'image (optionnel)
            groupes_acces: Groupes d'accès de l'utilisateur
            limit: Nombre final de résultats
            text_only: Uniquement recherche textuelle
            image_only: Uniquement recherche d'images
        
        Returns:
            Résultats fusionnés avec score RRF
        """
        if not groupes_acces:
            return []
        
        if text_only:
            if not query or not query.strip():
                return []
            return self.search_text_only(query, groupes_acces, limit=limit)
        
        text_results = []
        visual_rankings = []
        
        # 1. Recherche textuelle dans les passages
        if not image_only and query and query.strip():
            text_results = self.search_text_only(query, groupes_acces, limit=20)
        
        # 2. Recherche d'images par texte
        if query and query.strip():
            image_results = self.search_image_by_text(query, groupes_acces, limit=20)
            if image_results:
                visual_rankings.append(image_results)
        
        # 3. Si une image est fournie, recherche par similarité d'image
        if image_path and image_path.exists():
            similar_images = self.search_image_by_image(image_path, groupes_acces, limit=20)
            if similar_images:
                visual_rankings.append(similar_images)
        
        # Fusionner d'abord les voies visuelles pour éviter qu'elles ne comptent double face au texte
        visual_fused = self.reciprocal_rank_fusion(visual_rankings) if visual_rankings else []

        rankings = []
        weights = []
        if text_results:
            rankings.append(text_results)
            weights.append(1.0)
        if visual_fused:
            rankings.append(visual_fused)
            weights.append(0.98)

        # Fusion RRF finale
        if not rankings:
            return []
        
        fused_results = self.reciprocal_rank_fusion(rankings, weights=weights)
        
        # Retourner les top résultats
        return fused_results[:limit]
    
    def format_result(self, result: Dict) -> Dict:
        """
        Formate un résultat pour affichage
        
        Returns:
            Dict formaté avec les infos essentielles
        """
        payload = result['payload']
        groupes = payload.get('groupes_acces', [])
        if isinstance(groupes, str):
            groupes = [g.strip() for g in groupes.split(';') if g.strip()]
        
        formatted = {
            'element_uid': payload.get('element_uid', str(result.get('id', ''))),
            'document_id': payload['document_id'],
            'page': payload['page'],
            'element_type': payload['element_type'],
            'score': result.get('rrf_score', result.get('score', 0.0)),
            'famille_equipement': payload.get('famille_equipement', ''),
            'groupes_acces': groupes,
            'doc_version': payload.get('doc_version', ''),
            'equipement_id': payload.get('equipement_id', '')
        }
        
        # Ajouter le contenu selon le type
        if payload['element_type'] in ['passage', 'tableau']:
            content = payload.get('content', '')
            formatted['extract'] = (content[:200] + "...") if len(content) > 200 else content
        elif payload['element_type'] in ['figure', 'photo']:
            formatted['image_filename'] = payload.get('image_filename', '')
            formatted['image_path'] = payload.get('image_path', '')
        
        return formatted
