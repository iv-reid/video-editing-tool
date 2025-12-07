#!/usr/bin/env bash
# Family Face Swap Project - Setup Script for Linux/macOS/WSL
#
# This script:
# - Creates conda environments for SimSwap and ROOP
# - Installs PyTorch with CUDA support (if available)
# - Clones SimSwap and ROOP repositories
# - Creates data directories
#
# Usage:
#   bash setup.sh

set -euo pipefail

echo "======================================"
echo "Family Face Swap - Environment Setup"
echo "======================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check prerequisites
echo "Checking prerequisites..."

if ! command -v conda &> /dev/null; then
    echo -e "${RED}ERROR: conda not found${NC}"
    echo "Please install Miniconda or Mambaforge:"
    echo "  https://docs.conda.io/en/latest/miniconda.html"
    exit 1
fi

if ! command -v git &> /dev/null; then
    echo -e "${RED}ERROR: git not found${NC}"
    echo "Please install git:"
    echo "  https://git-scm.com/downloads"
    exit 1
fi

echo -e "${GREEN}✓ Prerequisites OK${NC}"
echo ""

# Detect CUDA
echo "Detecting CUDA..."
if command -v nvidia-smi &> /dev/null; then
    echo -e "${GREEN}✓ NVIDIA GPU detected${NC}"
    CUDA_AVAILABLE=true
    nvidia-smi --query-gpu=name --format=csv,noheader
else
    echo -e "${YELLOW}⚠ No NVIDIA GPU detected (CPU mode)${NC}"
    CUDA_AVAILABLE=false
fi
echo ""

# Create SimSwap environment
echo "Creating SimSwap environment..."
if conda env list | grep -q "^simswap-env "; then
    echo -e "${YELLOW}⚠ simswap-env already exists, skipping${NC}"
else
    conda create -n simswap-env python=3.8 -y
    echo -e "${GREEN}✓ SimSwap environment created${NC}"
fi

# Activate and install SimSwap dependencies
echo "Installing SimSwap dependencies..."
eval "$(conda shell.bash hook)"
conda activate simswap-env

if [ "$CUDA_AVAILABLE" = true ]; then
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
else
    pip install torch torchvision torchaudio
fi

pip install opencv-python pillow numpy pyyaml tqdm
pip install pydantic python-dotenv

echo -e "${GREEN}✓ SimSwap dependencies installed${NC}"
conda deactivate
echo ""

# Create ROOP environment
echo "Creating ROOP environment..."
if conda env list | grep -q "^roop-env "; then
    echo -e "${YELLOW}⚠ roop-env already exists, skipping${NC}"
else
    conda create -n roop-env python=3.10 -y
    echo -e "${GREEN}✓ ROOP environment created${NC}"
fi

# Activate and install ROOP dependencies
echo "Installing ROOP dependencies..."
conda activate roop-env

if [ "$CUDA_AVAILABLE" = true ]; then
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
else
    pip install torch torchvision torchaudio
fi

pip install opencv-python onnxruntime gradio insightface
pip install pydantic python-dotenv

echo -e "${GREEN}✓ ROOP dependencies installed${NC}"
conda deactivate
echo ""

# Clone repositories
echo "Cloning repositories..."

if [ -d "SimSwap" ]; then
    echo -e "${YELLOW}⚠ SimSwap/ already exists, skipping clone${NC}"
else
    git clone https://github.com/neuralchen/SimSwap.git
    echo -e "${GREEN}✓ SimSwap cloned${NC}"
fi

if [ -d "roop" ]; then
    echo -e "${YELLOW}⚠ roop/ already exists, skipping clone${NC}"
else
    git clone https://github.com/s0md3v/roop.git
    echo -e "${GREEN}✓ ROOP cloned${NC}"
fi
echo ""

# Create data directories
echo "Creating data directories..."
mkdir -p data/faces
mkdir -p data/source_videos
mkdir -p data/outputs
mkdir -p logs
mkdir -p tmp
mkdir -p configs
echo -e "${GREEN}✓ Data directories created${NC}"
echo ""

# Create .env from template
if [ ! -f ".env" ]; then
    echo "Creating .env from template..."
    cp .env.example .env
    echo -e "${GREEN}✓ .env created (customize as needed)${NC}"
else
    echo -e "${YELLOW}⚠ .env already exists, not overwriting${NC}"
fi
echo ""

# Download instructions
echo "======================================"
echo "Setup Complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Download SimSwap model weights:"
echo "   Visit: https://github.com/neuralchen/SimSwap#pretrained-models"
echo "   Download checkpoints and place them in:"
echo "     SimSwap/weights/"
echo ""
echo "2. Place your files:"
echo "   - Adult face images → data/faces/"
echo "   - Childhood videos → data/source_videos/"
echo ""
echo "3. Run face swap:"
echo "   conda activate simswap-env"
echo "   python run_swap.py --engine simswap \\"
echo "     --target data/source_videos/clip.mp4 \\"
echo "     --source data/faces/adult.jpg \\"
echo "     --out data/outputs/result.mp4 \\"
echo "     --simswap-size 512"
echo ""
echo "For ROOP GUI:"
echo "   conda activate roop-env"
echo "   python roop/run.py"
echo ""
echo -e "${GREEN}Happy face swapping!${NC}"
