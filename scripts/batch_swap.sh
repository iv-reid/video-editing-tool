#!/usr/bin/env bash
# Batch Face Swap Processing Script
#
# Process multiple videos with the same face image.
#
# Usage:
#   bash scripts/batch_swap.sh [engine] [face_image]
#
# Examples:
#   bash scripts/batch_swap.sh simswap data/faces/adult.jpg
#   bash scripts/batch_swap.sh roop data/faces/adult.jpg

set -euo pipefail

# Configuration
ENGINE="${1:-simswap}"
FACE="${2:-data/faces/adult.jpg}"
SRC_DIR="data/source_videos"
OUT_DIR="data/outputs"
MODEL_SIZE=512

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo "======================================"
echo "Batch Face Swap Processing"
echo "======================================"
echo "Engine: $ENGINE"
echo "Face: $FACE"
echo "Source: $SRC_DIR"
echo "Output: $OUT_DIR"
echo ""

# Validate inputs
if [ ! -f "$FACE" ]; then
    echo -e "${RED}ERROR: Face image not found: $FACE${NC}"
    exit 1
fi

if [ ! -d "$SRC_DIR" ]; then
    echo -e "${RED}ERROR: Source directory not found: $SRC_DIR${NC}"
    exit 1
fi

# Create output directory
mkdir -p "$OUT_DIR"

# Count videos
VIDEO_COUNT=$(find "$SRC_DIR" -maxdepth 1 -type f \( -name "*.mp4" -o -name "*.avi" -o -name "*.mov" -o -name "*.mkv" \) | wc -l)

if [ "$VIDEO_COUNT" -eq 0 ]; then
    echo -e "${YELLOW}No videos found in $SRC_DIR${NC}"
    exit 0
fi

echo -e "${GREEN}Found $VIDEO_COUNT video(s) to process${NC}"
echo ""

# Activate appropriate environment
if [ "$ENGINE" = "simswap" ]; then
    eval "$(conda shell.bash hook)"
    conda activate simswap-env
elif [ "$ENGINE" = "roop" ]; then
    eval "$(conda shell.bash hook)"
    conda activate roop-env
else
    echo -e "${RED}ERROR: Unknown engine: $ENGINE${NC}"
    echo "Supported engines: simswap, roop"
    exit 1
fi

# Process each video
PROCESSED=0
FAILED=0

for video in "$SRC_DIR"/*.{mp4,avi,mov,mkv}; do
    # Skip if glob didn't match
    [ -f "$video" ] || continue

    base=$(basename "$video")
    name="${base%.*}"
    ext="${base##*.}"
    output="$OUT_DIR/${name}_swapped.${ext}"

    echo "----------------------------------------"
    echo "Processing: $base"
    echo "Output: $(basename "$output")"
    echo ""

    # Check if already processed
    if [ -f "$output" ]; then
        echo -e "${YELLOW}⚠ Output exists, skipping${NC}"
        echo ""
        continue
    fi

    # Run swap
    if python run_swap.py \
        --engine "$ENGINE" \
        --target "$video" \
        --source "$FACE" \
        --out "$output" \
        --simswap-size "$MODEL_SIZE"; then
        echo -e "${GREEN}✓ Completed: $base${NC}"
        PROCESSED=$((PROCESSED + 1))
    else
        echo -e "${RED}✗ Failed: $base${NC}"
        FAILED=$((FAILED + 1))
    fi

    echo ""
done

# Summary
echo "======================================"
echo "Batch Processing Complete"
echo "======================================"
echo -e "${GREEN}Processed: $PROCESSED${NC}"
if [ "$FAILED" -gt 0 ]; then
    echo -e "${RED}Failed: $FAILED${NC}"
fi
echo "Output directory: $OUT_DIR"
echo ""

# Deactivate environment
conda deactivate

# Exit with error if any failed
if [ "$FAILED" -gt 0 ]; then
    exit 1
fi
