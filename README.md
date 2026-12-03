# 📚 MaintiDoc - Livrable 2 : Système RAG Multimodal

**Projet** : Assistant documentaire intelligent pour la maintenance des équipements de suivi sportif  
**Auteur** : BENLAAMA  
**Date** : Décembre 2026  
**Version** : v0.2-L2 (Livrable 2)

---

## 📋 Description du Projet

MaintiDoc est un système de Retrieval-Augmented Generation (RAG) multimodal conçu pour aider les techniciens et responsables de maintenance du stade fictif **Atlas Arena** à accéder rapidement à la documentation technique.

### Caractéristiques principales

- 🔍 **Recherche multimodale** : texte ET images (photos de panneaux, LEDs, écrans)
- 🔐 **Contrôle d'accès par groupe** : droits différenciés selon le rôle (techniciens capteurs, collecte, responsables)
- 📊 **Fusion intelligente** : combine résultats texte et image avec Reciprocal Rank Fusion (RRF)
- 🎯 **Corpus spécialisé** : 40 documents techniques (manuels, procédures, codes alarme, schémas)
- 🌐 **Interface web** : Streamlit pour une utilisation intuitive

---

## 📦 Contenu du Livrable

```
L2_MaintiDoc_BENLAAMA/
├── Corpus/                          # Corpus documentaire
│   ├── documents/
│   │   ├── famille_1/              # 17 docs capteurs/suivi
│   │   └── famille_2/              # 18 docs collecte/serveurs
│   ├── images/                     # 5 photos de référence
│   ├── inventaire.csv              # Métadonnées des documents
│   └── prompts_corpus.md           # Instructions génération corpus
│
├── config/
│   └── utilisateurs.yaml           # Configuration des 3 groupes d'accès
│
├── src/
│   ├── config.py                   # Configuration centralisée
│   ├── api.py                      # API FastAPI
│   ├── app_streamlit.py            # Interface utilisateur
│   ├── ingestion/                  # Modules d'ingestion
│   │   ├── pdf_extractor.py       # Extraction PDF (texte natif)
│   │   ├── ocr_processor.py       # OCR (Tesseract + EasyOCR)
│   │   └── chunker.py              # Découpage intelligent (512 chars)
│   ├── indexation/                 # Modules d'indexation
│   │   ├── text_embedder.py       # BGE-M3 embeddings (1024d)
│   │   ├── image_embedder.py      # CLIP multilingue embeddings
│   │   └── vector_store.py        # Interface Qdrant
│   ├── recherche/
│   │   └── multimodal_search.py   # Recherche + fusion RRF (k=60)
│   └── acces/
│       └── access_control.py      # Filtrage par groupe
│
├── scripts/
│   ├── ingest.py                   # Pipeline d'ingestion complète
│   ├── index.py                    # Indexation dans Qdrant
│   ├── benchmark_ocr.py            # Comparaison Tesseract vs EasyOCR
│   ├── benchmark_clip.py           # Comparaison 2 modèles CLIP
│   └── evaluer_recherche.py       # Évaluation Recall@5, MRR@10
│
├── tests/
│   └── test_acces.py               # 5 tests de contrôle d'accès
│
├── eval/
│   └── questions_test.csv          # 20 questions d'évaluation
│
├── results/                        # Résultats expérimentaux
│   ├── benchmark_outils.csv        # Comparaisons OCR + CLIP
│   ├── evaluation_texte.csv        # Résultats texte seul
│   ├── evaluation_multimodal.csv   # Résultats texte+image
│   └── captures/                   # 3 screenshots Streamlit
│
├── docker-compose.yml              # Services Qdrant, PostgreSQL, MinIO
├── requirements.txt                # Dépendances Python
├── .env.example                    # Template variables d'environnement
└── README.md                       # Ce fichier
```

---

## 🛠️ Installation

### Prérequis

- **Python** : 3.10+ (testé sur Python 3.13.2)
- **Docker** (optionnel) : pour Qdrant en conteneur ; par défaut `.env` active le stockage local persistant `QDRANT_LOCAL_PATH=data/qdrant_db` (aucun serveur externe requis)
- **OCR local** : RapidOCR (ONNX Runtime, inclus dans `requirements.txt`) et EasyOCR (PyTorch, inclus) — Tesseract optionnel si installé sur le système
- **GPU** (optionnel) : accélère BGE-M3 et CLIP ; fonctionne sur CPU (8 Go RAM, chargement séquentiel)

### Étape 1 : Cloner et préparer l'environnement

```powershell
# Se placer dans le répertoire du projet
cd c:\Users\IB\Desktop\L2_MaintiDoc_BENLAAMA

# Créer un environnement virtuel
python -m venv .venv

# Activer l'environnement (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Installer les dépendances
pip install -r requirements.txt

# Installer Tesseract OCR (si pas déjà fait)
# Windows : télécharger depuis https://github.com/UB-Mannheim/tesseract/wiki
# Ajouter le chemin d'installation dans PATH ou .env
```

### Étape 2 : Configurer les variables d'environnement

```powershell
# Copier le template
cp .env.example .env

# Éditer .env avec vos valeurs
# Exemple :
# QDRANT_URL=http://localhost:6333
# TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

### Étape 3 : Démarrer les services Docker

```powershell
# Démarrer Qdrant, PostgreSQL, MinIO
docker-compose up -d

# Vérifier que les services sont actifs
docker-compose ps
```

---

## 🚀 Utilisation

### Pipeline complet : Ingestion → Indexation → Recherche

#### 1. Ingestion des documents

```powershell
# Extraire le contenu de tous les PDFs (texte + OCR si nécessaire)
python scripts/ingest.py

# Sortie : fichiers JSON dans data/extracted/
```

#### 2. Indexation dans Qdrant

```powershell
# Créer les embeddings et indexer dans Qdrant
python scripts/index.py

# Collections créées : maintidoc_text, maintidoc_images
```

#### 3. Lancer l'API FastAPI

```powershell
# Démarrer le serveur API (port 8000)
python src/api.py

# API disponible sur http://localhost:8000
# Documentation Swagger : http://localhost:8000/docs
```

#### 4. Lancer l'interface Streamlit

```powershell
# Dans un autre terminal (environnement activé)
streamlit run src/app_streamlit.py

# Interface disponible sur http://localhost:8501
```

### Benchmarks et Évaluation

#### Benchmark OCR (Tesseract vs EasyOCR)

```powershell
python scripts/benchmark_ocr.py

# Compare les performances sur PDFs scannés
# Résultat : results/benchmark_outils.csv
```

#### Benchmark CLIP (2 modèles)

```powershell
python scripts/benchmark_clip.py

# Compare xlm-roberta-base vs large
# Résultat : ajouté à results/benchmark_outils.csv
```

#### Évaluation Recall@5 et MRR@10

```powershell
python scripts/evaluer_recherche.py

# Teste les 20 questions avec accès, contradictions, ambiguïtés
# Résultats :
#   - results/evaluation_texte.csv (texte seul)
#   - results/evaluation_multimodal.csv (texte+image)
```

### Tests de contrôle d'accès

```powershell
# Exécuter les 5 tests unitaires
pytest tests/test_acces.py -v

# Tests :
#   1. Vérification groupes utilisateurs
#   2. Accès autorisé par document
#   3. Blocage documents interdits
#   4. Filtrage résultats recherche
#   5. Ciblage direct document interdit
```

---

## 📊 Architecture Technique

### Stack Technologique

| Composant | Technologie | Version / Identifiant | Rôle |
|-----------|-------------|-----------------------|------|
| **Embeddings texte** | BGE-M3 (`BAAI/bge-m3`) | FlagEmbedding 1.4.2 | Encode chunks texte (1024d) |
| **Embeddings image** | CLIP multilingue (`xlm-roberta-base-ViT-B-32`, `laion5b_s13b_b90k`) | open-clip-torch 4.2.2 | Encode figures/photos et requêtes FR (512d) |
| **OCR** | RapidOCR (retenu) / EasyOCR (comparé) | rapidocr-onnxruntime 1.2.3 / easyocr 1.7.2 | Extraction texte PDF scannés |
| **Base vectorielle** | Qdrant (Docker ou stockage disque persistant `data/qdrant_db`) | qdrant-client 1.20.0 | Stockage + recherche vectorielle filtrée |
| **API** | FastAPI | fastapi 0.165.1 | Endpoints REST (`/search`, `/element_image`) |
| **Interface** | Streamlit | streamlit 1.68.0 | UI web de recherche multimodale |
| **Fusion** | RRF (`k=60`, fusion visuelle puis texte+visuel) | - | Combine scores texte et image |

> **Temps d'indexation mesuré sur le corpus complet (40 documents : 155 passages + 22 images, CPU 8 Go RAM)** : **503,18 s** (`8 min 23 s`, chargement séquentiel d'un modèle à la fois pour rester dans la RAM disponible).

### Modèle de Données

#### Collections Qdrant

**maintidoc_text** :
- Vecteurs : 1024 dimensions (BGE-M3)
- Payload :
  - `document_id` : identifiant unique
  - `content` : texte du chunk
  - `type` : manuel/procedure/code/fiche/historique/schema/note
  - `famille` : famille_1 (capteurs) ou famille_2 (collecte)
  - `groupes_acces` : liste des groupes autorisés
  - `page_num` : numéro de page
  - `chunk_id` : index du chunk dans le document

**maintidoc_images** :
- Vecteurs : 512 dimensions (CLIP)
- Payload :
  - `image_id` : identifiant unique
  - `source` : photo de référence ou extrait PDF
  - `description` : description textuelle
  - `groupes_acces` : liste des groupes autorisés
  - `metadata` : infos additionnelles

### Algorithme de Fusion (RRF)

```python
# Reciprocal Rank Fusion avec k=60
def compute_rrf_score(rank, k=60):
    return 1 / (k + rank)

# Pour chaque document :
score_final = score_rrf_texte + score_rrf_image
```

### Contrôle d'Accès

**3 groupes définis dans `config/utilisateurs.yaml`** :

1. **techniciens_capteurs** : accès famille_1 (TrackerEye, PulseVest, PulseDock)
2. **techniciens_collecte** : accès famille_2 (TagStation, MergeServer)
3. **responsables** : accès complet (famille_1 + famille_2)

Filtrage appliqué au niveau Qdrant via `must` filter :
```python
filter = models.Filter(
    must=[
        models.FieldCondition(
            key="groupes_acces",
            match=models.MatchAny(any=user_groups)
        )
    ]
)
```

---

## 🧪 Évaluation et Résultats

### Métriques Utilisées

- **Recall@5** : proportion des documents pertinents retrouvés dans le top-5
- **MRR@10** (Mean Reciprocal Rank) : inverse du rang du 1er document pertinent (top-10)

### Questions d'Évaluation (20 au total)

| Type | Nombre | Exemples |
|------|--------|----------|
| **Simples** | 10 | "Codes alarme gilet GPS", "Redémarrer service fusion" |
| **Avec photo** | 5+ | "LED rouge sur gilet", "Panneau orange serveur" |
| **Ambiguës** | 3 | "Remplacement caméra" (v1 ou v2 ?) |
| **Contradictoires** | 2 | Note piégée vs vraie procédure |
| **Accès** | 2 | Documents hors périmètre utilisateur |

### Résultats Mesurés (20 questions, `eval/questions_test.csv`)

#### Comparaison Texte seul vs Multimodal

| Métrique | Texte seul | Multimodal (RRF k=60) | Delta |
|----------|------------|-----------------------|-------|
| **Recall@5** | 94.74% (18/19) | 84.21% (16/19) | -10.53% |
| **MRR@10** | 0.778 | 0.765 | -0.013 |

*Note : Les 20 questions incluent `Q20` (test de refus d'accès `tech_collecte_01` → `0` fuite, bloqué en texte seul et multimodal). Les 3 échecs observés (`Q05`, `Q06`, `Q19`) sont détaillés dans le rapport.*

#### Efficacité du Contrôle d'Accès

- **6/6** tests automatisés passent (`pytest tests/test_acces.py -v`), incluant le pré-filtrage Qdrant (`MatchAny`) et le blocage HTTP `403` sur `/element_image`.
- **0** fuite de documents interdits.

---

## 📸 Captures d'Écran

Les 3 captures requises sont stockées dans `results/captures/` :

1. **recherche_texte.png** : Recherche textuelle classique
2. **recherche_photo.png** : Recherche avec upload d'image
3. **acces_refuse.png** : Blocage accès document interdit

---

## 🐛 Résolution de Problèmes

### Problème : Services Docker ne démarrent pas

```powershell
# Vérifier les logs
docker-compose logs

# Recréer les conteneurs
docker-compose down
docker-compose up -d --force-recreate
```

### Problème : Erreur Tesseract not found

```powershell
# Vérifier l'installation
tesseract --version

# Si absent, installer et ajouter au PATH
# Ou spécifier le chemin dans .env :
# TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

### Problème : Out of Memory lors de l'indexation

```python
# Réduire la taille des batchs dans scripts/index.py
BATCH_SIZE = 10  # au lieu de 50
```

### Problème : API retourne 500 Internal Server Error

```powershell
# Vérifier que Qdrant est accessible
curl http://localhost:6333/collections

# Vérifier que les collections existent
curl http://localhost:6333/collections/maintidoc_text
```

---

## 🔧 Développement et Extension

### Ajouter un Nouveau Groupe d'Accès

1. Éditer `config/utilisateurs.yaml` :
```yaml
tech_new_04:
  nom: "Nouveau Technicien"
  groupes:
    - nouveau_groupe
```

2. Mettre à jour `Corpus/inventaire.csv` :
```csv
document_id,format,groupe_acces,...
nouveau_doc.pdf,pdf_texte,nouveau_groupe,...
```

3. Ré-ingérer et ré-indexer le document

### Ajouter un Nouveau Type de Document

1. Créer le PDF dans `Corpus/documents/famille_X/`
2. Ajouter une ligne dans `Corpus/inventaire.csv`
3. Lancer `python scripts/ingest.py`
4. Lancer `python scripts/index.py`

### Changer le Modèle d'Embeddings

```python
# Dans src/indexation/text_embedder.py
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"  # au lieu de BGE-M3

# Attention : changer la dimension des vecteurs dans vector_store.py
TEXT_VECTOR_SIZE = 384  # dimension du nouveau modèle
```

---

## 📚 Références et Documentation

### Modèles Utilisés

- **BGE-M3** : [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) - Embeddings multilingues
- **CLIP** : [laion/CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k](https://huggingface.co/laion/CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k)
- **Tesseract** : [github.com/tesseract-ocr](https://github.com/tesseract-ocr/tesseract)
- **EasyOCR** : [github.com/JaidedAI/EasyOCR](https://github.com/JaidedAI/EasyOCR)

### Technologies

- **Qdrant** : [qdrant.tech/documentation](https://qdrant.tech/documentation/)
- **FastAPI** : [fastapi.tiangolo.com](https://fastapi.tiangolo.com/)
- **Streamlit** : [docs.streamlit.io](https://docs.streamlit.io/)
- **PyMuPDF** : [pymupdf.readthedocs.io](https://pymupdf.readthedocs.io/)

### Articles de Référence

- Reciprocal Rank Fusion : [Cormack et al. 2009](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)
- CLIP : [Radford et al. 2021](https://arxiv.org/abs/2103.00020)
- BGE : [Xiao et al. 2023](https://arxiv.org/abs/2309.07597)

---

## 👤 Auteur et Contact

**BENLAAMA**  
Projet universitaire - Livrable 2  
Décembre 2026

---

## 📄 Licence

Ce projet est un travail universitaire fictif à des fins pédagogiques.  
Le corpus et les documents sont entièrement synthétiques.

---

## ✅ Checklist de Livraison

- [x] Structure complète du projet
- [x] 40 documents PDF dans Corpus/
- [x] Ingestion (PDF natif + OCR)
- [x] Indexation BGE-M3 + CLIP
- [x] Recherche multimodale avec RRF
- [x] Contrôle d'accès 3 groupes
- [x] API FastAPI avec endpoint /search
- [x] Interface Streamlit
- [x] Benchmarks OCR (2 outils)
- [x] Benchmarks CLIP (2 modèles)
- [x] 20 questions d'évaluation
- [x] Scripts d'évaluation Recall@5 + MRR@10
- [x] 6 tests unitaires contrôle d'accès (`pytest tests/test_acces.py -v`)
- [x] 3 captures d'écran (`results/captures/`)
- [x] Résultats CSV générés (`results/`)
- [x] Docker Compose + mode Qdrant disque local
- [x] README complet
- [x] requirements.txt
- [x] Rapport 8-12 pages (`L2_MaintiDoc_BENLAAMA_Rapport.pdf`)
- [x] Veille technologique 3 pages (`L2_MaintiDoc_BENLAAMA_Veille.pdf`)

---

**Fin du README - MaintiDoc v2.0**
