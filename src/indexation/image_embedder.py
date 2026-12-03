"""Génération d'embeddings d'images avec CLIP"""
import torch
import open_clip
from PIL import Image
import numpy as np
from typing import List, Union
from pathlib import Path


class ImageEmbedder:
    """Embedder d'images multilingue avec CLIP"""
    
    def __init__(self, model_name: str = "xlm-roberta-base-ViT-B-32", 
                 pretrained: str = "laion5b_s13b_b90k"):
        """
        Args:
            model_name: Nom du modèle CLIP (multilingue)
            pretrained: Dataset de pré-entraînement
        """
        self.model_name = model_name
        self.pretrained = pretrained
        
        print(f"Chargement du modèle CLIP : {model_name}")
        
        # Déterminer le device
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Device: {self.device}")
        
        # Charger le modèle CLIP multilingue
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(
            model_name,
            pretrained=pretrained
        )
        
        self.model = self.model.to(self.device)
        self.model.eval()
        
        # Tokenizer pour le texte
        self.tokenizer = open_clip.get_tokenizer(model_name)
        
        # Dimension des embeddings (compatible ViT et SigLIP/TimmModel)
        if hasattr(self.model.visual, "output_dim"):
            self.dimension = int(self.model.visual.output_dim)
        else:
            with torch.no_grad():
                dummy = self.preprocess(Image.new("RGB", (224, 224))).unsqueeze(0).to(self.device)
                self.dimension = int(self.model.encode_image(dummy).shape[-1])
        
        print(f"✓ Modèle CLIP chargé (dimension: {self.dimension})")
    
    def encode_images(self, image_paths: Union[str, Path, List[Union[str, Path]]]) -> np.ndarray:
        """
        Encode une ou plusieurs images
        
        Args:
            image_paths: Chemin ou liste de chemins d'images
        
        Returns:
            Array numpy de shape (n_images, dimension)
        """
        if isinstance(image_paths, (str, Path)):
            image_paths = [image_paths]
        
        embeddings = []
        
        with torch.no_grad():
            for img_path in image_paths:
                try:
                    # Charger et prétraiter l'image
                    image = Image.open(img_path).convert('RGB')
                    image_input = self.preprocess(image).unsqueeze(0).to(self.device)
                    
                    # Encoder
                    image_features = self.model.encode_image(image_input)
                    
                    # Normaliser
                    image_features = image_features / image_features.norm(dim=-1, keepdim=True)
                    
                    embeddings.append(image_features.cpu().numpy()[0])
                    
                except Exception as e:
                    print(f"Erreur lors de l'encodage de {img_path}: {e}")
                    # Vecteur zéro en cas d'erreur
                    embeddings.append(np.zeros(self.dimension))
        
        return np.array(embeddings)
    
    def encode_text(self, texts: Union[str, List[str]]) -> np.ndarray:
        """
        Encode un ou plusieurs textes (pour recherche texte->image)
        
        Args:
            texts: Texte ou liste de textes
        
        Returns:
            Array numpy de shape (n_texts, dimension)
        """
        if isinstance(texts, str):
            texts = [texts]
        
        with torch.no_grad():
            # Tokenize
            text_tokens = self.tokenizer(texts).to(self.device)
            
            # Encoder
            text_features = self.model.encode_text(text_tokens)
            
            # Normaliser
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)
            
            return text_features.cpu().numpy()
    
    def get_dimension(self) -> int:
        """Retourne la dimension des embeddings"""
        return self.dimension


class MultilingualCLIPEmbedder(ImageEmbedder):
    """Alias pour clarté"""
    pass
