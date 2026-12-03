"""Génération d'embeddings texte avec BGE-M3"""
from FlagEmbedding import BGEM3FlagModel
import numpy as np
from typing import List, Union
import torch


class TextEmbedder:
    """Embedder de texte multilingue avec BGE-M3"""
    
    def __init__(self, model_name: str = "BAAI/bge-m3", use_fp16: bool = True):
        """
        Args:
            model_name: Nom du modèle HuggingFace
            use_fp16: Utiliser FP16 pour économiser la mémoire
        """
        self.model_name = model_name
        self.use_fp16 = use_fp16
        
        print(f"Chargement du modèle BGE-M3 : {model_name}")
        
        # Charger le modèle
        self.model = BGEM3FlagModel(
            model_name,
            use_fp16=use_fp16
        )
        
        self.dimension = 1024  # BGE-M3 dimension
        
        print(f"✓ Modèle chargé (dimension: {self.dimension})")
    
    def encode(self, texts: Union[str, List[str]], batch_size: int = 32) -> np.ndarray:
        """
        Encode un ou plusieurs textes
        
        Args:
            texts: Texte ou liste de textes
            batch_size: Taille de batch
        
        Returns:
            Array numpy de shape (n_texts, dimension)
        """
        if isinstance(texts, str):
            texts = [texts]
        
        # Encoder avec BGE-M3
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            max_length=512  # Longueur max pour BGE-M3
        )['dense_vecs']
        
        return np.array(embeddings)
    
    def encode_queries(self, queries: Union[str, List[str]]) -> np.ndarray:
        """
        Encode des requêtes (queries)
        Note: BGE-M3 utilise le même encodage pour queries et documents
        
        Args:
            queries: Requête ou liste de requêtes
        
        Returns:
            Array numpy de shape (n_queries, dimension)
        """
        return self.encode(queries)
    
    def get_dimension(self) -> int:
        """Retourne la dimension des embeddings"""
        return self.dimension
