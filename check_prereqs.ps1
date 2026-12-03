# Script de vérification des prérequis MaintiDoc
# Usage: .\check_prereqs.ps1

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "MaintiDoc - Vérification des Prérequis" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

$allOk = $true

# 1. Python
Write-Host "[1/6] Python..." -NoNewline
try {
    $pythonVersion = python --version 2>&1
    if ($pythonVersion -match "Python 3\.(\d+)") {
        $minorVersion = [int]$matches[1]
        if ($minorVersion -ge 10) {
            Write-Host " ✅ $pythonVersion" -ForegroundColor Green
        } else {
            Write-Host " ⚠️ $pythonVersion (Python 3.10+ recommandé)" -ForegroundColor Yellow
        }
    } else {
        Write-Host " ❌ Version non détectée" -ForegroundColor Red
        $allOk = $false
    }
} catch {
    Write-Host " ❌ Python non trouvé" -ForegroundColor Red
    $allOk = $false
}

# 2. Docker
Write-Host "[2/6] Docker..." -NoNewline
try {
    $dockerVersion = docker --version 2>&1
    if ($dockerVersion -match "Docker version") {
        Write-Host " ✅ $dockerVersion" -ForegroundColor Green
        
        # Vérifier que Docker tourne
        $dockerInfo = docker info 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Host "      ⚠️ Docker n'est pas démarré. Lancez Docker Desktop." -ForegroundColor Yellow
            $allOk = $false
        }
    } else {
        Write-Host " ❌ Docker non trouvé" -ForegroundColor Red
        $allOk = $false
    }
} catch {
    Write-Host " ❌ Docker non trouvé" -ForegroundColor Red
    $allOk = $false
}

# 3. Docker Compose
Write-Host "[3/6] Docker Compose..." -NoNewline
try {
    $composeVersion = docker-compose --version 2>&1
    if ($composeVersion -match "version") {
        Write-Host " ✅ $composeVersion" -ForegroundColor Green
    } else {
        Write-Host " ❌ Version non détectée" -ForegroundColor Red
        $allOk = $false
    }
} catch {
    Write-Host " ❌ Docker Compose non trouvé" -ForegroundColor Red
    $allOk = $false
}

# 4. Tesseract
Write-Host "[4/6] Tesseract OCR..." -NoNewline
try {
    $tesseractVersion = tesseract --version 2>&1
    if ($tesseractVersion -match "tesseract") {
        Write-Host " ✅ Trouvé" -ForegroundColor Green
    } else {
        Write-Host " ⚠️ Non trouvé dans PATH" -ForegroundColor Yellow
        Write-Host "      Installez depuis: https://github.com/UB-Mannheim/tesseract/wiki" -ForegroundColor Yellow
    }
} catch {
    Write-Host " ⚠️ Non trouvé dans PATH" -ForegroundColor Yellow
    Write-Host "      Installez depuis: https://github.com/UB-Mannheim/tesseract/wiki" -ForegroundColor Yellow
    Write-Host "      Ou spécifiez le chemin dans .env: TESSERACT_CMD=" -ForegroundColor Yellow
}

# 5. Environnement virtuel
Write-Host "[5/6] Environnement virtuel..." -NoNewline
if (Test-Path ".venv") {
    Write-Host " ✅ Trouvé (.venv)" -ForegroundColor Green
} else {
    Write-Host " ⚠️ Non trouvé" -ForegroundColor Yellow
    Write-Host "      Créez-le avec: python -m venv .venv" -ForegroundColor Yellow
}

# 6. Fichier .env
Write-Host "[6/6] Configuration (.env)..." -NoNewline
if (Test-Path ".env") {
    Write-Host " ✅ Trouvé" -ForegroundColor Green
} else {
    Write-Host " ⚠️ Non trouvé" -ForegroundColor Yellow
    Write-Host "      Copiez .env.example vers .env: Copy-Item .env.example .env" -ForegroundColor Yellow
}

# Résumé
Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan

if ($allOk) {
    Write-Host "✅ Tous les prérequis sont satisfaits!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Prochaines étapes:" -ForegroundColor Yellow
    Write-Host "  1. Activer l'environnement: .\.venv\Scripts\Activate.ps1" -ForegroundColor White
    Write-Host "  2. Installer les dépendances: pip install -r requirements.txt" -ForegroundColor White
    Write-Host "  3. Lancer le pipeline: .\run_all.ps1" -ForegroundColor White
} else {
    Write-Host "⚠️ Certains prérequis manquent" -ForegroundColor Yellow
    Write-Host "Corrigez les problèmes ci-dessus avant de continuer." -ForegroundColor Yellow
}

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Vérification du corpus
Write-Host "Vérification du corpus..." -ForegroundColor Cyan
$famille1Count = (Get-ChildItem "Corpus/documents/famille_1/*.pdf" -ErrorAction SilentlyContinue).Count
$famille2Count = (Get-ChildItem "Corpus/documents/famille_2/*.pdf" -ErrorAction SilentlyContinue).Count
$imagesCount = (Get-ChildItem "Corpus/images/*.jpg" -ErrorAction SilentlyContinue).Count

Write-Host "  - Famille 1 (capteurs): $famille1Count documents" -ForegroundColor White
Write-Host "  - Famille 2 (collecte): $famille2Count documents" -ForegroundColor White
Write-Host "  - Images de référence: $imagesCount images" -ForegroundColor White

if ($famille1Count -ge 17 -and $famille2Count -ge 18 -and $imagesCount -ge 5) {
    Write-Host "  ✅ Corpus complet (40 docs + 5 images)" -ForegroundColor Green
} else {
    Write-Host "  ⚠️ Corpus incomplet (attendu: 17+18+5)" -ForegroundColor Yellow
}

Write-Host ""
