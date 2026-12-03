# Script de correction rapide pour le problème PyMuPDF
# Usage: .\QUICK_FIX.ps1

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "MaintiDoc - Correction Installation" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Vérifier Python
Write-Host "[1/3] Vérification de Python..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
Write-Host "Version détectée: $pythonVersion" -ForegroundColor White

if ($pythonVersion -match "Python 3\.13") {
    Write-Host ""
    Write-Host "⚠️  PROBLÈME: Python 3.13 est trop récent!" -ForegroundColor Red
    Write-Host ""
    Write-Host "PyMuPDF n'a pas de version pré-compilée pour Python 3.13." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "SOLUTIONS RECOMMANDÉES:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Option 1 (RAPIDE): Installer Python 3.11" -ForegroundColor Green
    Write-Host "  1. Télécharger: https://www.python.org/downloads/release/python-31110/" -ForegroundColor White
    Write-Host "  2. Installer (cocher 'Add to PATH')" -ForegroundColor White
    Write-Host "  3. Supprimer .venv: Remove-Item -Recurse -Force .venv" -ForegroundColor White
    Write-Host "  4. Recréer: py -3.11 -m venv .venv" -ForegroundColor White
    Write-Host "  5. Activer: .\.venv\Scripts\Activate.ps1" -ForegroundColor White
    Write-Host "  6. Installer: pip install -r requirements.txt" -ForegroundColor White
    Write-Host ""
    Write-Host "Option 2 (TRÈS RAPIDE): Utiliser requirements minimal" -ForegroundColor Green
    Write-Host "  1. Activer: .\.venv\Scripts\Activate.ps1" -ForegroundColor White
    Write-Host "  2. Installer: pip install -r requirements.minimal.txt" -ForegroundColor White
    Write-Host "  (Utilise pdfplumber au lieu de PyMuPDF)" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Option 3 (LONG): Installer Visual Studio Build Tools" -ForegroundColor Yellow
    Write-Host "  Télécharger: https://visualstudio.microsoft.com/downloads/" -ForegroundColor White
    Write-Host "  Build Tools for Visual Studio 2022 (6 GB, 30 min)" -ForegroundColor White
    Write-Host ""
    
    # Proposer d'essayer l'installation alternative
    $choice = Read-Host "Voulez-vous essayer requirements.minimal.txt maintenant? (o/n)"
    
    if ($choice -eq "o" -or $choice -eq "O" -or $choice -eq "y" -or $choice -eq "Y") {
        Write-Host ""
        Write-Host "[2/3] Activation de l'environnement..." -ForegroundColor Yellow
        & .\.venv\Scripts\Activate.ps1
        
        Write-Host ""
        Write-Host "[3/3] Installation des dépendances minimales..." -ForegroundColor Yellow
        pip install --upgrade pip
        pip install -r requirements.minimal.txt
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "✅ Installation réussie!" -ForegroundColor Green
            Write-Host ""
            Write-Host "Note: Cette version utilise pdfplumber au lieu de PyMuPDF." -ForegroundColor Cyan
            Write-Host "Vous devrez peut-être modifier légèrement src/ingestion/pdf_extractor.py" -ForegroundColor Cyan
            Write-Host ""
            Write-Host "Prochaines étapes:" -ForegroundColor Yellow
            Write-Host "  1. Lancer le pipeline: .\run_all.ps1" -ForegroundColor White
        } else {
            Write-Host ""
            Write-Host "❌ Installation échouée." -ForegroundColor Red
            Write-Host "Essayez d'installer Python 3.11 (Option 1 ci-dessus)" -ForegroundColor Yellow
        }
    } else {
        Write-Host ""
        Write-Host "Installation annulée. Suivez l'Option 1 ou 3 ci-dessus." -ForegroundColor Yellow
    }
    
} elseif ($pythonVersion -match "Python 3\.1[01]") {
    Write-Host "✅ Python 3.10/3.11 détecté - Compatible!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Essayons d'installer PyMuPDF pré-compilé..." -ForegroundColor Yellow
    
    & .\.venv\Scripts\Activate.ps1
    pip install --upgrade pip
    pip install PyMuPDF --only-binary :all:
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ PyMuPDF installé!" -ForegroundColor Green
        Write-Host "Installation du reste des dépendances..." -ForegroundColor Yellow
        pip install -r requirements.txt
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "✅ Toutes les dépendances installées!" -ForegroundColor Green
            Write-Host ""
            Write-Host "Prochaines étapes:" -ForegroundColor Yellow
            Write-Host "  1. Lancer le pipeline: .\run_all.ps1" -ForegroundColor White
        }
    } else {
        Write-Host "⚠️  PyMuPDF pré-compilé non disponible." -ForegroundColor Yellow
        Write-Host "Essayez requirements.minimal.txt ou installez Build Tools" -ForegroundColor Yellow
    }
    
} else {
    Write-Host "✅ Version Python acceptable" -ForegroundColor Green
    Write-Host ""
    Write-Host "Essai d'installation..." -ForegroundColor Yellow
    & .\.venv\Scripts\Activate.ps1
    pip install --upgrade pip
    pip install -r requirements.txt
}

Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "Pour plus de détails, consultez:" -ForegroundColor White
Write-Host "  - INSTALL_FIX.md (solutions détaillées)" -ForegroundColor White
Write-Host "  - requirements.minimal.txt (version simplifiée)" -ForegroundColor White
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""
