"""Configuration centralisée du projet"""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Configuration générale du projet"""
    
    # Chemins
    PROJECT_ROOT: Path = Path(__file__).parent.parent
    CORPUS_DIR: Path = PROJECT_ROOT / "Corpus"
    DATA_DIR: Path = PROJECT_ROOT / "data"
    RESULTS_DIR: Path = PROJECT_ROOT / "results"
    
    # Qdrant
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_IN_MEMORY: bool = False  # True = mémoire éphémère, False = disque local ou serveur
    QDRANT_LOCAL_PATH: Optional[str] = str(PROJECT_ROOT / "data" / "qdrant_db")
    QDRANT_COLLECTION_TEXT: str = "maintidoc_text"
    QDRANT_COLLECTION_IMAGE: str = "maintidoc_images"
    
    # PostgreSQL
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "maintidoc"
    POSTGRES_USER: str = "maintidoc_user"
    POSTGRES_PASSWORD: str = "changeme"
    
    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "maintidoc-files"
    MINIO_USE_SSL: bool = False
    
    # Modèles
    TEXT_EMBEDDING_MODEL: str = "BAAI/bge-m3"
    IMAGE_EMBEDDING_MODEL: str = "xlm-roberta-base-ViT-B-32"
    IMAGE_EMBEDDING_PRETRAINED: str = "laion5b_s13b_b90k"
    EMBEDDING_DIMENSION: int = 1024
    
    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    STREAMLIT_PORT: int = 8501
    
    # Chunk settings
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    
    # OCR (optional)
    TESSERACT_CMD: str = ""
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Instance globale
settings = Settings()


# Database URL
def get_postgres_url():
    """Génère l'URL de connexion PostgreSQL"""
    return (
        f"postgresql://{settings.POSTGRES_USER}:{settings.POSTGRES_PASSWORD}"
        f"@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}"
    )
