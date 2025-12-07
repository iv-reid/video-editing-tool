#!/usr/bin/env python3
"""
Verify SimSwap model weights are correctly installed.
"""

import sys
from pathlib import Path

def main():
    """Verify all SimSwap weights."""
    print("=" * 70)
    print("SimSwap Weights Verification")
    print("=" * 70)
    print()

    simswap_dir = Path("SimSwap")
    if not simswap_dir.exists():
        print("[ERROR] SimSwap directory not found!")
        return 1

    # Required files
    required_files = [
        ("arcface_model/arcface_checkpoint.tar", "ArcFace model", 190),
        ("checkpoints/people/latest_net_G.pth", "Generator model", 200),
        ("checkpoints/people/latest_net_D1.pth", "Discriminator 1", 25),
        ("checkpoints/people/latest_net_D2.pth", "Discriminator 2", 25),
    ]

    all_ok = True
    total_size = 0

    for file_path, description, min_size_mb in required_files:
        full_path = simswap_dir / file_path

        if full_path.exists():
            size_mb = full_path.stat().st_size / (1024 * 1024)
            total_size += size_mb

            if size_mb >= min_size_mb:
                print(f"  [OK] {description:20s} - {size_mb:6.1f} MB")
            else:
                print(f"  [WARNING] {description:20s} - {size_mb:6.1f} MB (expected >{min_size_mb} MB)")
                all_ok = False
        else:
            print(f"  [MISSING] {description}")
            all_ok = False

    # Check insightface models (optional - will download on first run)
    insightface_models = simswap_dir / "insightface_func/models"
    if insightface_models.exists() and list(insightface_models.iterdir()):
        print(f"  [OK] insightface models  - installed")
    else:
        print(f"  [INFO] insightface models - will auto-download on first run")

    print()
    print(f"Total model size: {total_size:.1f} MB (~{total_size/1024:.2f} GB)")
    print()

    if all_ok:
        print("=" * 70)
        print("[SUCCESS] All SimSwap weights verified!")
        print("=" * 70)
        print()
        print("You're ready to use SimSwap!")
        print()
        print("Quick test:")
        print("  python run_swap.py --help")
        print()
        print("Run a swap:")
        print("  python run_swap.py \\")
        print("    --engine simswap \\")
        print("    --target data/source_videos/your_video.mp4 \\")
        print("    --source data/faces/your_face.jpg \\")
        print("    --out data/outputs/result.mp4 \\")
        print("    --simswap-size 512")
        return 0
    else:
        print("=" * 70)
        print("[WARNING] Some files are missing or incomplete")
        print("=" * 70)
        print()
        print("Download from:")
        print("  https://drive.google.com/drive/folders/1jV6_0FIMPC53FZ2HzZNJZGMe55bbu17R")
        return 1

if __name__ == "__main__":
    sys.exit(main())
