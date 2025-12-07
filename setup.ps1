# Family Face Swap Project - Setup Script for Windows PowerShell
#
# This script:
# - Creates conda environments for SimSwap and ROOP
# - Installs PyTorch with CUDA support (if available)
# - Clones SimSwap and ROOP repositories
# - Creates data directories
#
# Usage (Run as Administrator):
#   .\setup.ps1

#Requires -RunAsAdministrator

Write-Host "======================================"
Write-Host "Family Face Swap - Environment Setup"
Write-Host "======================================"
Write-Host ""

# Check prerequisites
Write-Host "Checking prerequisites..."

# Check conda
try {
    $null = Get-Command conda -ErrorAction Stop
    Write-Host "✓ conda found" -ForegroundColor Green
} catch {
    Write-Host "ERROR: conda not found" -ForegroundColor Red
    Write-Host "Please install Miniconda or Mambaforge:"
    Write-Host "  https://docs.conda.io/en/latest/miniconda.html"
    exit 1
}

# Check git
try {
    $null = Get-Command git -ErrorAction Stop
    Write-Host "✓ git found" -ForegroundColor Green
} catch {
    Write-Host "ERROR: git not found" -ForegroundColor Red
    Write-Host "Please install git:"
    Write-Host "  https://git-scm.com/downloads"
    exit 1
}

Write-Host ""

# Detect CUDA
Write-Host "Detecting CUDA..."
try {
    $null = Get-Command nvidia-smi -ErrorAction Stop
    Write-Host "✓ NVIDIA GPU detected" -ForegroundColor Green
    nvidia-smi --query-gpu=name --format=csv,noheader
    $cudaAvailable = $true
} catch {
    Write-Host "⚠ No NVIDIA GPU detected (CPU mode)" -ForegroundColor Yellow
    $cudaAvailable = $false
}
Write-Host ""

# Function to check if conda environment exists
function Test-CondaEnv {
    param($envName)
    $envs = conda env list | Out-String
    return $envs -match "^$envName\s"
}

# Create SimSwap environment
Write-Host "Creating SimSwap environment..."
if (Test-CondaEnv "simswap-env") {
    Write-Host "⚠ simswap-env already exists, skipping" -ForegroundColor Yellow
} else {
    conda create -n simswap-env python=3.8 -y
    Write-Host "✓ SimSwap environment created" -ForegroundColor Green
}

# Install SimSwap dependencies
Write-Host "Installing SimSwap dependencies..."
conda activate simswap-env

if ($cudaAvailable) {
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
} else {
    pip install torch torchvision torchaudio
}

pip install opencv-python pillow numpy pyyaml tqdm
pip install pydantic python-dotenv

Write-Host "✓ SimSwap dependencies installed" -ForegroundColor Green
conda deactivate
Write-Host ""

# Create ROOP environment
Write-Host "Creating ROOP environment..."
if (Test-CondaEnv "roop-env") {
    Write-Host "⚠ roop-env already exists, skipping" -ForegroundColor Yellow
} else {
    conda create -n roop-env python=3.10 -y
    Write-Host "✓ ROOP environment created" -ForegroundColor Green
}

# Install ROOP dependencies
Write-Host "Installing ROOP dependencies..."
conda activate roop-env

if ($cudaAvailable) {
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
} else {
    pip install torch torchvision torchaudio
}

pip install opencv-python onnxruntime gradio insightface
pip install pydantic python-dotenv

Write-Host "✓ ROOP dependencies installed" -ForegroundColor Green
conda deactivate
Write-Host ""

# Clone repositories
Write-Host "Cloning repositories..."

if (Test-Path "SimSwap") {
    Write-Host "⚠ SimSwap\ already exists, skipping clone" -ForegroundColor Yellow
} else {
    git clone https://github.com/neuralchen/SimSwap.git
    Write-Host "✓ SimSwap cloned" -ForegroundColor Green
}

if (Test-Path "roop") {
    Write-Host "⚠ roop\ already exists, skipping clone" -ForegroundColor Yellow
} else {
    git clone https://github.com/s0md3v/roop.git
    Write-Host "✓ ROOP cloned" -ForegroundColor Green
}
Write-Host ""

# Create data directories
Write-Host "Creating data directories..."
$directories = @(
    "data\faces",
    "data\source_videos",
    "data\outputs",
    "logs",
    "tmp",
    "configs"
)

foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
}
Write-Host "✓ Data directories created" -ForegroundColor Green
Write-Host ""

# Create .env from template
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env from template..."
    Copy-Item ".env.example" ".env"
    Write-Host "✓ .env created (customize as needed)" -ForegroundColor Green
} else {
    Write-Host "⚠ .env already exists, not overwriting" -ForegroundColor Yellow
}
Write-Host ""

# Download instructions
Write-Host "======================================"
Write-Host "Setup Complete!"
Write-Host "======================================"
Write-Host ""
Write-Host "Next steps:"
Write-Host ""
Write-Host "1. Download SimSwap model weights:"
Write-Host "   Visit: https://github.com/neuralchen/SimSwap#pretrained-models"
Write-Host "   Download checkpoints and place them in:"
Write-Host "     SimSwap\weights\"
Write-Host ""
Write-Host "2. Place your files:"
Write-Host "   - Adult face images → data\faces\"
Write-Host "   - Childhood videos → data\source_videos\"
Write-Host ""
Write-Host "3. Run face swap:"
Write-Host "   conda activate simswap-env"
Write-Host "   python run_swap.py --engine simswap \"
Write-Host "     --target data\source_videos\clip.mp4 \"
Write-Host "     --source data\faces\adult.jpg \"
Write-Host "     --out data\outputs\result.mp4 \"
Write-Host "     --simswap-size 512"
Write-Host ""
Write-Host "For ROOP GUI:"
Write-Host "   conda activate roop-env"
Write-Host "   python roop\run.py"
Write-Host ""
Write-Host "Happy face swapping!" -ForegroundColor Green
