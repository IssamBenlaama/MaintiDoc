# Script PowerShell pour exécuter le pipeline complet MaintiDoc
# Usage: .\run_all.ps1

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "MaintiDoc - Pipeline d'exécution complète" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# 1. Vérifier l'environnement virtuel
Write-Host "[1/9] Vérification de l'environnement virtuel..." -ForegroundColor Yellow
if (-not (Test-Path ".venv\Scripts\Activate.ps1")) {
    Write-Host "ERREUR: Environnement virtuel non trouvé. Créez-le avec: python -m venv .venv" -ForegroundColor Red
    exit 1
}

# Activer l'environnement virtuel
Write-Host "Activation de l'environnement virtuel..." -ForegroundColor Green
& .\.venv\Scripts\Activate.ps1

# 2. Vérifier Docker
Write-Host ""
Write-Host "[2/9] Vérification des services Docker..." -ForegroundColor Yellow
$dockerStatus = docker-compose ps --services --filter "status=running" 2>$null
if ($LASTEXITCODE -ne 0 -or -not $dockerStatus) {
    Write-Host "Les services Docker ne sont pas démarrés. Démarrage..." -ForegroundColor Yellow
    docker-compose up -d
    Write-Host "Attente de 10 secondes pour que les services démarrent..." -ForegroundColor Yellow
    Start-Sleep -Seconds 10
} else {
    Write-Host "Services Docker actifs: $($dockerStatus -join ', ')" -ForegroundColor Green
}

# 3. Créer les répertoires nécessaires
Write-Host ""
Write-Host "[3/9] Création des répertoires de sortie..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "data/extracted" | Out-Null
New-Item -ItemType Directory -Force -Path "data/indexed" | Out-Null
New-Item -ItemType Directory -Force -Path "results" | Out-Null
New-Item -ItemType Directory -Force -Path "results/captures" | Out-Null
Write-Host "Répertoires créés." -ForegroundColor Green

# 4. Ingestion des documents
Write-Host ""
Write-Host "[4/9] Ingestion des documents PDF..." -ForegroundColor Yellow
Write-Host "Cela peut prendre plusieurs minutes (40 documents à traiter)..." -ForegroundColor Cyan
python scripts/ingest.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERREUR lors de l'ingestion. Vérifiez les logs." -ForegroundColor Red
    exit 1
}
Write-Host "Ingestion terminée." -ForegroundColor Green

# 5. Indexation dans Qdrant
Write-Host ""
Write-Host "[5/9] Indexation dans Qdrant (BGE-M3 + CLIP)..." -ForegroundColor Yellow
Write-Host "Cela peut prendre 10-15 minutes selon votre machine..." -ForegroundColor Cyan
python scripts/index.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERREUR lors de l'indexation. Vérifiez les logs." -ForegroundColor Red
    exit 1
}
Write-Host "Indexation terminée." -ForegroundColor Green

# 6. Benchmark OCR
Write-Host ""
Write-Host "[6/9] Benchmark OCR (Tesseract vs EasyOCR)..." -ForegroundColor Yellow
python scripts/benchmark_ocr.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "ATTENTION: Erreur lors du benchmark OCR. Continuons..." -ForegroundColor Yellow
}
Write-Host "Benchmark OCR terminé." -ForegroundColor Green

# 7. Benchmark CLIP
Write-Host ""
Write-Host "[7/9] Benchmark CLIP (2 modèles)..." -ForegroundColor Yellow
python scripts/benchmark_clip.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "ATTENTION: Erreur lors du benchmark CLIP. Continuons..." -ForegroundColor Yellow
}
Write-Host "Benchmark CLIP terminé." -ForegroundColor Green

# 8. Évaluation (Recall@5 et MRR@10)
Write-Host ""
Write-Host "[8/9] Évaluation avec les 20 questions..." -ForegroundColor Yellow
Write-Host "Comparaison texte seul vs multimodal..." -ForegroundColor Cyan
python scripts/evaluer_recherche.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "ATTENTION: Erreur lors de l'évaluation. Continuons..." -ForegroundColor Yellow
}
Write-Host "Évaluation terminée." -ForegroundColor Green

# 9. Tests d'accès
Write-Host ""
Write-Host "[9/9] Tests de contrôle d'accès..." -ForegroundColor Yellow
pytest tests/test_acces.py -v
if ($LASTEXITCODE -ne 0) {
    Write-Host "ATTENTION: Certains tests ont échoué." -ForegroundColor Yellow
}
Write-Host "Tests terminés." -ForegroundColor Green

# Résumé
Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "Pipeline terminé!" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Fichiers générés:" -ForegroundColor Green
Write-Host "  - data/extracted/*.json (documents ingérés)" -ForegroundColor White
Write-Host "  - results/benchmark_outils.csv (comparaisons OCR + CLIP)" -ForegroundColor White
Write-Host "  - results/evaluation_texte.csv (résultats texte seul)" -ForegroundColor White
Write-Host "  - results/evaluation_multimodal.csv (résultats multimodal)" -ForegroundColor White
Write-Host ""
Write-Host "Prochaines étapes:" -ForegroundColor Yellow
Write-Host "  1. Lancer l'API: python src/api.py" -ForegroundColor White
Write-Host "  2. Dans un autre terminal, lancer Streamlit: streamlit run src/app_streamlit.py" -ForegroundColor White
Write-Host "  3. Capturer les 3 screenshots requis" -ForegroundColor White
Write-Host ""
