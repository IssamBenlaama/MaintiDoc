"""Gestion du stockage vectoriel avec Qdrant"""
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, 
    Filter, FieldCondition, MatchAny
)
from typing import List, Dict, Optional
import numpy as np
from uuid import UUID, NAMESPACE_DNS, uuid4, uuid5


class VectorStore:
    """Interface avec Qdrant pour le stockage vectoriel"""
    
    def __init__(self, host: str = "localhost", port: int = 6333,
                 in_memory: bool = False, local_path: Optional[str] = None):
        """
        Args:
            host: Hôte Qdrant
            port: Port Qdrant
            in_memory: Si True, utilise Qdrant en mémoire (sans Docker)
            local_path: Chemin disque persistant pour Qdrant local (sans Docker)
        """
        if in_memory:
            self.client = QdrantClient(":memory:")
            print(f"✓ Qdrant démarré en mode mémoire (sans Docker)")
        elif local_path:
            self.client = QdrantClient(path=local_path)
            print(f"✓ Qdrant local persistant ouvert ({local_path})")
        else:
            self.client = QdrantClient(host=host, port=port)
            print(f"✓ Connecté à Qdrant sur {host}:{port}")
    
    def create_collection(self, collection_name: str, vector_size: int, 
                         distance: str = "Cosine"):
        """
        Crée une collection Qdrant
        
        Args:
            collection_name: Nom de la collection
            vector_size: Dimension des vecteurs
            distance: Métrique de distance (Cosine, Dot, Euclid)
        """
        try:
            # Supprimer si existe
            self.client.delete_collection(collection_name)
        except:
            pass
        
        # Créer la collection
        self.client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE if distance == "Cosine" else Distance.DOT
            )
        )
        
        print(f"✓ Collection '{collection_name}' créée (dimension: {vector_size})")
    
    def upsert_points(self, collection_name: str, embeddings: np.ndarray, 
                     payloads: List[Dict], ids: Optional[List[str]] = None):
        """
        Insère ou met à jour des points
        
        Args:
            collection_name: Nom de la collection
            embeddings: Array numpy (n, dimension)
            payloads: Liste de métadonnées (un dict par point)
            ids: Liste d'IDs (générés si None)
        """
        if ids is None:
            point_ids = [str(uuid4()) for _ in range(len(embeddings))]
        else:
            point_ids = []
            for raw_id in ids:
                try:
                    point_ids.append(str(UUID(str(raw_id))))
                except ValueError:
                    point_ids.append(str(uuid5(NAMESPACE_DNS, str(raw_id))))
        
        points = [
            PointStruct(
                id=point_ids[i],
                vector=embeddings[i].tolist(),
                payload=payloads[i]
            )
            for i in range(len(embeddings))
        ]
        
        # Insérer par batches
        batch_size = 100
        for i in range(0, len(points), batch_size):
            batch = points[i:i+batch_size]
            self.client.upsert(
                collection_name=collection_name,
                points=batch
            )
        
        print(f"✓ {len(points)} points insérés dans '{collection_name}'")
    
    def search(self, collection_name: str, query_vector: np.ndarray, 
              limit: int = 5, filters: Optional[Dict] = None) -> List[Dict]:
        """
        Recherche par similarité vectorielle
        
        Args:
            collection_name: Nom de la collection
            query_vector: Vecteur de requête (1D array)
            limit: Nombre de résultats
            filters: Filtres sur les métadonnées (ex: groupes d'accès)
        
        Returns:
            Liste de résultats avec score et payload
        """
        # Construire les filtres Qdrant
        query_filter = None
        
        if filters and 'groupes_acces' in filters:
            # Filtrer par groupes d'accès (si vide, aucun résultat autorisé)
            groupes = filters['groupes_acces']
            if not isinstance(groupes, list):
                groupes = [groupes]
            groupes = [g for g in groupes if g]
            if not groupes:
                return []
            
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="groupes_acces",
                        match=MatchAny(any=groupes)
                    )
                ]
            )
        
        # Recherche via query_points (compatible qdrant-client >= 1.16)
        response = self.client.query_points(
            collection_name=collection_name,
            query=query_vector.tolist() if isinstance(query_vector, np.ndarray) else query_vector,
            limit=limit,
            query_filter=query_filter,
            with_payload=True
        )
        results = response.points
        
        # Formater les résultats
        formatted_results = []
        for result in results:
            formatted_results.append({
                'id': result.payload.get('element_uid', str(result.id)) if result.payload else str(result.id),
                'score': result.score,
                'payload': result.payload
            })
        
        return formatted_results
    
    def get_collection_info(self, collection_name: str) -> Dict:
        """Récupère les infos d'une collection"""
        info = self.client.get_collection(collection_name)
        return {
            'name': collection_name,
            'vectors_count': getattr(info, 'vectors_count', None) or info.points_count,
            'points_count': info.points_count
        }
