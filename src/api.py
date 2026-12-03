"""API FastAPI pour MaintiDoc"""
from fastapi import FastAPI, HTTPException, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict
from pathlib import Path
import base64
import json
import shutil
import uuid

from src.config import settings
from src.acces.access_control import AccessControl


# Modèles Pydantic
class SearchRequest(BaseModel):
    query: str = ""
    user_id: str
    image_filename: Optional[str] = None
    image_b64: Optional[str] = None
    limit: int = 5
    top_k: Optional[int] = None
    text_only: bool = False
    image_only: bool = False


class SearchResult(BaseModel):
    element_uid: str = ""
    document_id: str
    page: int
    element_type: str
    score: float
    extract: Optional[str] = None
    image_filename: Optional[str] = None
    image_path: Optional[str] = None
    famille_equipement: str = ""
    groupes_acces: List[str] = []
    doc_version: str = ""
    equipement_id: str = ""


class SearchResponse(BaseModel):
    results: List[SearchResult]
    total: int
    user_id: str
    user_groups: List[str]


# Initialiser FastAPI
app = FastAPI(
    title="MaintiDoc API",
    description="API de recherche multimodale pour la maintenance",
    version="0.2.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Variables globales (initialisées au démarrage)
text_embedder = None
image_embedder = None
vector_store = None
search_engine = None
access_control = AccessControl()
upload_dir = Path("data/uploads")
upload_dir.mkdir(parents=True, exist_ok=True)


def _load_element_catalog() -> Dict[str, Dict]:
    """Charge le catalogue des éléments ingérés pour contrôler l'accès direct aux images/pages."""
    catalog: Dict[str, Dict] = {}
    for fname in ("image_elements.json", "text_elements.json"):
        fpath = settings.DATA_DIR / fname
        if fpath.exists():
            with open(fpath, "r", encoding="utf-8") as f:
                for item in json.load(f):
                    uid = item.get("element_uid")
                    if uid:
                        catalog[uid] = item
    return catalog


@app.on_event("startup")
async def startup_event():
    """Initialisation rapide au démarrage (modèles chargés à la demande pour économiser la RAM)."""
    global vector_store, access_control

    from src.indexation.vector_store import VectorStore

    print("🚀 Démarrage de l'API MaintiDoc...")
    vector_store = VectorStore(
        host=settings.QDRANT_HOST,
        port=settings.QDRANT_PORT,
        in_memory=settings.QDRANT_IN_MEMORY,
        local_path=settings.QDRANT_LOCAL_PATH if not settings.QDRANT_IN_MEMORY else None,
    )
    access_control = AccessControl()
    print("✓ API prête (chargement paresseux des encodeurs activé) !")


def _ensure_text_embedder():
    global text_embedder, image_embedder, search_engine
    import gc, psutil
    if text_embedder is None:
        if image_embedder is not None and psutil.virtual_memory().available < 2.5 * (1024 ** 3):
            image_embedder = None
            search_engine = None
            gc.collect()
        from src.indexation.text_embedder import TextEmbedder
        text_embedder = TextEmbedder(model_name=settings.TEXT_EMBEDDING_MODEL)
    return text_embedder


def _ensure_image_embedder():
    global text_embedder, image_embedder, search_engine
    import gc, psutil
    if image_embedder is None:
        if text_embedder is not None and psutil.virtual_memory().available < 2.0 * (1024 ** 3):
            text_embedder = None
            search_engine = None
            gc.collect()
        from src.indexation.image_embedder import MultilingualCLIPEmbedder
        image_embedder = MultilingualCLIPEmbedder(
            model_name=settings.IMAGE_EMBEDDING_MODEL,
            pretrained=settings.IMAGE_EMBEDDING_PRETRAINED,
        )
    return image_embedder


def _run_search(query: str, image_path: Optional[Path], user_groups: List[str], limit: int, text_only: bool, image_only: bool):
    from src.recherche.multimodal_search import MultimodalSearch
    if text_only:
        te = _ensure_text_embedder()
        return MultimodalSearch(te, None, vector_store).search_text_only(query, user_groups, limit=limit)
    if image_only:
        ie = _ensure_image_embedder()
        return MultimodalSearch(None, ie, vector_store).search_multimodal(
            query=query, image_path=image_path, groupes_acces=user_groups, limit=limit, image_only=True
        )
    # Multimodal: pré-calcul texte puis visuel sans saturer la RAM
    text_res = []
    if query and query.strip():
        te = _ensure_text_embedder()
        text_res = MultimodalSearch(te, None, vector_store).search_text_only(query, user_groups, limit=20)
    ie = _ensure_image_embedder()
    mm = MultimodalSearch(None, ie, vector_store)
    visual_rankings = []
    if query and query.strip():
        ir = mm.search_image_by_text(query, user_groups, limit=20)
        if ir:
            visual_rankings.append(ir)
    if image_path and image_path.exists():
        sr = mm.search_image_by_image(image_path, user_groups, limit=20)
        if sr:
            visual_rankings.append(sr)
    visual_fused = mm.reciprocal_rank_fusion(visual_rankings) if visual_rankings else []
    rankings, weights = [], []
    if text_res:
        rankings.append(text_res)
        weights.append(1.0)
    if visual_fused:
        rankings.append(visual_fused)
        weights.append(0.98)
    if not rankings:
        return []
    return mm.reciprocal_rank_fusion(rankings, weights=weights)[:limit]


@app.get("/")
async def root():
    """Point d'entrée racine"""
    return {
        "name": "MaintiDoc API",
        "version": "0.2.0",
        "status": "running"
    }


@app.get("/users")
async def list_users():
    """Liste des utilisateurs"""
    users = access_control.list_users()
    
    users_info = []
    for user_id in users:
        info = access_control.get_user_info(user_id)
        users_info.append({
            "user_id": user_id,
            "nom": info['nom'],
            "groupes": info['groupes']
        })
    
    return {"users": users_info}


@app.post("/upload_image")
async def upload_image(file: UploadFile = File(...)):
    """Upload d'une image pour recherche"""
    
    # Sauvegarder temporairement
    file_path = upload_dir / file.filename
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {
        "filename": file.filename,
        "path": str(file_path),
        "message": "Image uploadée avec succès"
    }


@app.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """
    Recherche multimodale
    
    - **query**: Question en texte
    - **user_id**: Identifiant de l'utilisateur
    - **image_filename**: Nom de fichier image (optionnel, uploadé via /upload_image)
    - **limit**: Nombre de résultats (défaut: 5)
    """
    # Vérifier l'utilisateur
    user_groups = access_control.get_user_groups(request.user_id)
    
    if not user_groups:
        raise HTTPException(status_code=403, detail="Utilisateur non autorisé")
    
    effective_limit = request.top_k if request.top_k is not None else request.limit
    
    # Chemin de l'image si fournie (nom de fichier ou base64)
    image_path = None
    temp_b64_path = None
    if request.image_filename:
        safe_name = Path(request.image_filename).name
        image_path = upload_dir / safe_name
        if not image_path.exists():
            raise HTTPException(status_code=404, detail="Image non trouvée")
    elif request.image_b64:
        temp_b64_path = upload_dir / f"tmp_{uuid.uuid4().hex}.jpg"
        with open(temp_b64_path, "wb") as f:
            f.write(base64.b64decode(request.image_b64))
        image_path = temp_b64_path
    
    try:
        results = _run_search(
            query=request.query,
            image_path=image_path,
            user_groups=user_groups,
            limit=effective_limit,
            text_only=request.text_only,
            image_only=request.image_only
        )
    finally:
        if temp_b64_path and temp_b64_path.exists():
            temp_b64_path.unlink(missing_ok=True)
    
    # Formater les résultats
    from src.recherche.multimodal_search import MultimodalSearch
    formatter = MultimodalSearch(None, None, vector_store)
    formatted_results = []
    
    for result in results:
        formatted = formatter.format_result(result)
        formatted_results.append(SearchResult(**formatted))
    
    return SearchResponse(
        results=formatted_results,
        total=len(formatted_results),
        user_id=request.user_id,
        user_groups=user_groups
    )


@app.get("/element_image")
async def get_element_image(element_uid: str = Query(...), user_id: str = Query(...)):
    """Retourne l'image d'un élément uniquement si l'utilisateur est autorisé."""
    user_groups = access_control.get_user_groups(user_id)
    if not user_groups:
        raise HTTPException(status_code=403, detail="Utilisateur non autorisé")
    
    catalog = _load_element_catalog()
    elem = catalog.get(element_uid)
    if not elem:
        raise HTTPException(status_code=404, detail="Élément introuvable")
    
    if not access_control.can_access_document(user_id, elem.get("groupes_acces", [])):
        raise HTTPException(status_code=403, detail="Accès refusé à cette ressource")
    
    img_path_str = elem.get("image_path") or elem.get("storage_ref")
    if not img_path_str or not Path(img_path_str).exists():
        raise HTTPException(status_code=404, detail="Fichier image introuvable")
    
    return FileResponse(img_path_str)


@app.get("/collections/info")
async def collections_info():
    """Informations sur les collections Qdrant"""
    text_info = vector_store.get_collection_info(settings.QDRANT_COLLECTION_TEXT)
    image_info = vector_store.get_collection_info(settings.QDRANT_COLLECTION_IMAGE)
    
    return {
        "text_collection": text_info,
        "image_collection": image_info
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)
