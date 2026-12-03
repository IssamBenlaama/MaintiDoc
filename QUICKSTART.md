# 🚀 Guide de Démarrage Rapide - MaintiDoc L2

**DEADLINE: 23h59 aujourd'hui**

Ce guide vous permet d'exécuter tout le pipeline en **3 étapes simples**.

---

## ⚡ Étape 1: Installation (5-10 min)

### 1.1 Prérequis

Vérifiez que vous avez:
- ✅ **Python 3.10+** installé: `python --version`
- ✅ **Docker Desktop** lancé
- ✅ **Tesseract OCR** installé (pour l'OCR)

**Installation Tesseract (Windows):**
1. Télécharger: https://github.com/UB-Mannheim/tesseract/wiki
2. Installer (noter le chemin, ex: `C:\Program Files\Tesseract-OCR`)
3. Si Tesseract n'est pas dans PATH, éditez `.env` et ajoutez:
   ```
   TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
   ```

### 1.2 Installation des dépendances

```powershell
# Depuis le répertoire du projet
cd c:\Users\IB\Desktop\L2_MaintiDoc_BENLAAMA

# Créer l'environnement virtuel
python -m venv .venv

# Activer l'environnement (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Installer les dépendances (cela va prendre quelques minutes)
pip install -r requirements.txt

# Installer PyTorch avec CUDA si vous avez un GPU (optionnel mais recommandé)
# pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

---

## 🔄 Étape 2: Exécution du Pipeline (20-30 min)

### Option A: Script Automatique (RECOMMANDÉ)

```powershell
# Lance tout le pipeline automatiquement
.\run_all.ps1
```

Le script va:
1. ✅ Démarrer Docker (Qdrant, PostgreSQL, MinIO)
2. ✅ Ingérer les 40 documents PDF
3. ✅ Indexer avec BGE-M3 et CLIP
4. ✅ Lancer les benchmarks (OCR + CLIP)
5. ✅ Évaluer avec les 20 questions
6. ✅ Exécuter les tests d'accès

**Durée estimée**: 20-30 minutes (selon votre machine)

### Option B: Étape par Étape (si le script échoue)

```powershell
# 1. Démarrer Docker
docker-compose up -d

# Attendre 10 secondes que les services démarrent
Start-Sleep -Seconds 10

# 2. Ingérer les documents
python scripts/ingest.py

# 3. Indexer dans Qdrant
python scripts/index.py

# 4. Benchmarks
python scripts/benchmark_ocr.py
python scripts/benchmark_clip.py

# 5. Évaluation
python scripts/evaluer_recherche.py

# 6. Tests
pytest tests/test_acces.py -v
```

---

## 📸 Étape 3: Interface et Screenshots (10 min)

### 3.1 Démarrer l'API et Streamlit

**Terminal 1 - API FastAPI:**
```powershell
# Activer l'environnement si pas déjà fait
.\.venv\Scripts\Activate.ps1

# Lancer l'API
python src/api.py

# L'API sera disponible sur http://localhost:8000
```

**Terminal 2 - Interface Streamlit:**
```powershell
# Dans un nouveau terminal
cd c:\Users\IB\Desktop\L2_MaintiDoc_BENLAAMA
.\.venv\Scripts\Activate.ps1

# Lancer Streamlit
streamlit run src/app_streamlit.py

# L'interface s'ouvrira automatiquement dans votre navigateur
# ou allez sur http://localhost:8501
```

### 3.2 Capturer les 3 Screenshots Requis

Une fois Streamlit ouvert dans votre navigateur:

#### Screenshot 1: **Recherche Textuelle** (`recherche_texte.png`)

1. Dans l'onglet "🔍 Recherche Textuelle"
2. Sélectionner un utilisateur (ex: "Technicien Capteurs")
3. Mode: "Texte + Image"
4. Entrer une question: **"Comment redémarrer le service de fusion ?"**
5. Cliquer "🔍 Rechercher"
6. **Prendre un screenshot** de la page avec les résultats
7. Sauvegarder dans `results/captures/recherche_texte.png`

#### Screenshot 2: **Recherche par Image** (`recherche_photo.png`)

1. Aller dans l'onglet "📷 Recherche par Image"
2. Uploader une image du dossier `Corpus/images/` (ex: `photo_gilet_led_rouge.jpg`)
3. Cliquer "🔍 Rechercher documents similaires"
4. **Prendre un screenshot** des résultats
5. Sauvegarder dans `results/captures/recherche_photo.png`

#### Screenshot 3: **Accès Refusé** (`acces_refuse.png`)

1. Retour à l'onglet "🔍 Recherche Textuelle"
2. Sélectionner **"Technicien Capteurs"** (groupe limité)
3. Poser une question sur un document **famille_2** (non autorisé):
   - **"Procédure de redémarrage du serveur MergeServer"**
4. Les résultats devraient être vides ou filtré (documents hors périmètre exclus)
5. **Prendre un screenshot** montrant l'absence de résultats interdits
6. Sauvegarder dans `results/captures/acces_refuse.png`

**Alternative pour Screenshot 3:** Si vous voulez montrer un message d'erreur explicite, vous pouvez modifier temporairement l'API pour retourner une erreur 403 au lieu de filtrer silencieusement.

---

## ✅ Vérification Finale

### Fichiers à Vérifier Avant Soumission

```powershell
# Lister tous les fichiers requis
Get-ChildItem -Recurse -File | Select-Object FullName | Out-File -FilePath "structure_finale.txt"
```

**Checklist des livrables:**

📁 **Corpus/**
- ✅ 40 documents PDF (17 famille_1 + 18 famille_2)
- ✅ 5 images de référence
- ✅ inventaire.csv

📁 **results/**
- ✅ benchmark_outils.csv (comparaisons OCR + CLIP)
- ✅ evaluation_texte.csv (résultats texte seul)
- ✅ evaluation_multimodal.csv (résultats multimodal)
- ✅ captures/recherche_texte.png
- ✅ captures/recherche_photo.png
- ✅ captures/acces_refuse.png

📁 **Code source:**
- ✅ src/ (tous les modules Python)
- ✅ scripts/ (ingestion, indexation, benchmarks, évaluation)
- ✅ tests/ (test_acces.py)
- ✅ docker-compose.yml
- ✅ requirements.txt
- ✅ README.md

📁 **Évaluation:**
- ✅ eval/questions_test.csv (20 questions)

---

## 🐛 Résolution de Problèmes Fréquents

### Erreur: "Docker daemon not running"
```powershell
# Lancer Docker Desktop manuellement
# Puis relancer: docker-compose up -d
```

### Erreur: "Tesseract not found"
```powershell
# Vérifier l'installation
tesseract --version

# Si pas trouvé, éditer .env et ajouter le chemin complet:
# TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

### Erreur: "Out of Memory" lors de l'indexation
```python
# Réduire la taille des batchs dans scripts/index.py
# Changer BATCH_SIZE = 50 en BATCH_SIZE = 10
```

### Streamlit ne se lance pas
```powershell
# Vérifier que l'API est lancée (port 8000)
# Puis dans un nouveau terminal:
streamlit run src/app_streamlit.py --server.port 8501
```

### Qdrant: Connection Refused
```powershell
# Vérifier que Qdrant est actif
docker-compose ps

# Si non actif, redémarrer
docker-compose restart qdrant

# Vérifier l'accès
curl http://localhost:6333/collections
```

---

## 📦 Création du ZIP Final

```powershell
# Créer l'archive de livraison (exclure .venv et data)
Compress-Archive -Path * -DestinationPath "L2_MaintiDoc_BENLAAMA.zip" -Force -Exclude ".venv", "data", ".git"

# Vérifier la taille
Get-Item "L2_MaintiDoc_BENLAAMA.zip" | Select-Object Name, @{Name="Size (MB)";Expression={[math]::Round($_.Length / 1MB, 2)}}
```

---

## ⏱️ Timeline Estimée

| Étape | Durée | Cumul |
|-------|-------|-------|
| Installation | 5-10 min | 10 min |
| Exécution pipeline | 20-30 min | 40 min |
| Interface + Screenshots | 10 min | 50 min |
| Vérification + ZIP | 5 min | 55 min |
| **TOTAL** | **~1 heure** | - |

---

## 📧 Support

En cas de problème:
1. Vérifiez les logs: `docker-compose logs`
2. Consultez le README.md complet
3. Vérifiez les issues connues ci-dessus

**Bon courage pour la deadline! 🚀**
