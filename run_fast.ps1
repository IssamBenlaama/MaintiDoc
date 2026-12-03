# Script PowerShell RAPIDE pour MaintiDoc (sans Docker, mode mémoire)
# Usage: .\run_fast.ps1

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "MaintiDoc - Pipeline RAPIDE (Qdrant in-memory)" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# 1. Activer l'environnement virtuel
Write-Host "[1/7] Activation de l'environnement virtuel..." -ForegroundColor Yellow
if (-not (Test-Path ".venv\Scripts\Activate.ps1")) {
    Write-Host "ERREUR: Environnement virtuel non trouvé." -ForegroundColor Red
    exit 1
}
& .\.venv\Scripts\Activate.ps1
Write-Host "✓ Environnement activé" -ForegroundColor Green

# 2. Créer les répertoires
Write-Host ""
Write-Host "[2/7] Création des répertoires..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "data/extracted" | Out-Null
New-Item -ItemType Directory -Force -Path "data/indexed" | Out-Null
New-Item -ItemType Directory -Force -Path "results" | Out-Null
New-Item -ItemType Directory -Force -Path "results/captures" | Out-Null
Write-Host "✓ Répertoires créés" -ForegroundColor Green

# 3. Ingestion (long ~15-20 min)
Write-Host ""
Write-Host "[3/7] Ingestion des PDF (~15-20 min)..." -ForegroundColor Yellow
Write-Host "      Traitement de 35 PDFs avec OCR..." -ForegroundColor Cyan
python scripts/ingest.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ ERREUR lors de l'ingestion" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Ingestion terminée" -ForegroundColor Green

# 4. Indexation
Write-Host ""
Write-Host "[4/7] Indexation dans Qdrant (~10-15 min)..." -ForegroundColor Yellow
Write-Host "      BGE-M3 (texte) + CLIP (images)..." -ForegroundColor Cyan
python scripts/index.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ ERREUR lors de l'indexation" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Indexation terminée" -ForegroundColor Green

# 5. Benchmarks (~5-10 min)
Write-Host ""
Write-Host "[5/7] Benchmarks OCR + CLIP (~5-10 min)..." -ForegroundColor Yellow
python scripts/benchmark_ocr.py
python scripts/benchmark_clip.py
Write-Host "✓ Benchmarks terminés" -ForegroundColor Green

# 6. Évaluation (~3-5 min)
Write-Host ""
Write-Host "[6/7] Évaluation Recall@5 et MRR@10 (~3-5 min)..." -ForegroundColor Yellow
python scripts/evaluer_recherche.py
Write-Host "✓ Évaluation terminée" -ForegroundColor Green

# 7. Tests d'accès
Write-Host ""
Write-Host "[7/7] Tests de contrôle d'accès..." -ForegroundColor Yellow
pytest tests/test_acces.py -v --tb=short
Write-Host "✓ Tests terminés" -ForegroundColor Green

# Résumé
Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "✓ PIPELINE TERMINÉ!" -ForegroundColor Green
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Fichiers générés:" -ForegroundColor Yellow
Write-Host "  ✓ data/extracted/*.json" -ForegroundColor White
Write-Host "  ✓ results/benchmark_outils.csv" -ForegroundColor White
Write-Host "  ✓ results/evaluation_texte.csv" -ForegroundColor White
Write-Host "  ✓ results/evaluation_multimodal.csv" -ForegroundColor White
Write-Host ""
Write-Host "PROCHAINES ÉTAPES:" -ForegroundColor Cyan
Write-Host "  1. Lancer l'API:" -ForegroundColor Yellow
Write-Host "     python src/api.py" -ForegroundColor White
Write-Host ""
Write-Host "  2. Dans NOUVEAU terminal, lancer Streamlit:" -ForegroundColor Yellow
Write-Host "     .\.venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "     streamlit run src/app_streamlit.py" -ForegroundColor White
Write-Host ""
Write-Host "  3. Capturer 3 screenshots pour le rapport" -ForegroundColor Yellow
Write-Host ""
Write-Host "Temps estimé total: 35-50 minutes" -ForegroundColor Cyan
Write-Host ""
