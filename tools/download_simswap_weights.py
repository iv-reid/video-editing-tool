#!/usr/bin/env python3
"""
Download SimSwap model weights automatically.
"""

import os
import sys
import urllib.request
from pathlib import Path
from tqdm import tqdm
import zipfile
import tarfile

class DownloadProgressBar(tqdm):
    def update_to(self, b=1, bsize=1, tsize=None):
        if tsize is not None:
            self.total = tsize
        self.update(b * bsize - self.n)

def download_url(url, output_path):
    """Download a file with progress bar."""
    print(f"Downloading: {output_path.name}")
    with DownloadProgressBar(unit='B', unit_scale=True, miniters=1, desc=output_path.name) as t:
        urllib.request.urlretrieve(url, filename=output_path, reporthook=t.update_to)
    print(f"  [OK] Downloaded: {output_path}")

def extract_zip(zip_path, extract_to):
    """Extract a zip file."""
    print(f"Extracting: {zip_path.name}")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)
    print(f"  [OK] Extracted to: {extract_to}")

def extract_tar(tar_path, extract_to):
    """Extract a tar file."""
    print(f"Extracting: {tar_path.name}")
    with tarfile.open(tar_path, 'r') as tar_ref:
        tar_ref.extractall(extract_to)
    print(f"  [OK] Extracted to: {extract_to}")

def main():
    """Download all required SimSwap weights."""
    print("=" * 70)
    print("SimSwap Model Weights Downloader")
    print("=" * 70)
    print()

    simswap_dir = Path("SimSwap")
    if not simswap_dir.exists():
        print("[ERROR] SimSwap directory not found!")
        return 1

    os.chdir(simswap_dir)

    # Create directories
    arcface_dir = Path("arcface_model")
    arcface_dir.mkdir(exist_ok=True)

    insightface_models_dir = Path("insightface_func/models")
    insightface_models_dir.mkdir(parents=True, exist_ok=True)

    # File URLs from SimSwap GitHub releases
    files_to_download = [
        {
            "url": "https://github.com/neuralchen/SimSwap/releases/download/1.0/arcface_checkpoint.tar",
            "output": arcface_dir / "arcface_checkpoint.tar",
            "extract": False,
        },
        {
            "url": "https://github.com/neuralchen/SimSwap/releases/download/1.0/checkpoints.zip",
            "output": Path("checkpoints.zip"),
            "extract": True,
            "extract_to": Path("."),
        },
    ]

    # Download insightface antelope model
    # Note: The OneDrive link in the script may be temporary, using a more stable approach
    print("[INFO] For insightface models (antelope), you may need to download manually from:")
    print("  https://onedrive.live.com/?authkey=%21ADJ0aAOSsc90neY&cid=4A83B6B633B029CC&id=4A83B6B633B029CC%215837")
    print("  Or the model will be downloaded automatically when first running SimSwap")
    print()

    # Download files
    for i, file_info in enumerate(files_to_download, 1):
        print(f"[{i}/{len(files_to_download)}] Processing: {file_info['output'].name}")

        # Check if already exists
        if file_info['output'].exists():
            print(f"  [SKIP] File already exists")
            if file_info.get('extract'):
                extract_to = file_info.get('extract_to', file_info['output'].parent)
                if file_info['output'].suffix == '.zip':
                    extract_zip(file_info['output'], extract_to)
                file_info['output'].unlink()  # Remove zip after extraction
            continue

        try:
            # Download
            download_url(file_info['url'], file_info['output'])

            # Extract if needed
            if file_info.get('extract'):
                extract_to = file_info.get('extract_to', file_info['output'].parent)
                if file_info['output'].suffix == '.zip':
                    extract_zip(file_info['output'], extract_to)
                elif file_info['output'].suffix == '.tar':
                    extract_tar(file_info['output'], extract_to)

                # Clean up archive
                file_info['output'].unlink()
                print(f"  [OK] Cleaned up archive")

        except Exception as e:
            print(f"  [ERROR] Failed to download {file_info['output'].name}: {e}")
            print(f"  [INFO] Please download manually from:")
            print(f"    {file_info['url']}")
            continue

        print()

    # Verify downloads
    print("=" * 70)
    print("Verification")
    print("=" * 70)
    print()

    required_files = [
        ("arcface_model/arcface_checkpoint.tar", "ArcFace checkpoint"),
        ("checkpoints", "SimSwap checkpoints (directory)"),
    ]

    all_ok = True
    for file_path, description in required_files:
        path = Path(file_path)
        if path.exists():
            if path.is_file():
                size_mb = path.stat().st_size / (1024 * 1024)
                print(f"  [OK] {description}: {size_mb:.1f} MB")
            else:
                print(f"  [OK] {description}: directory exists")
        else:
            print(f"  [MISSING] {description}")
            all_ok = False

    print()
    if all_ok:
        print("[SUCCESS] All required files downloaded!")
        print()
        print("Next steps:")
        print("  1. Verify installation: python ../verify_installation.py")
        print("  2. Add your videos to: ../data/source_videos/")
        print("  3. Add your face images to: ../data/faces/")
        print("  4. Run: python ../run_swap.py --help")
    else:
        print("[WARNING] Some files are missing.")
        print("Please download them manually from:")
        print("  https://drive.google.com/drive/folders/1jV6_0FIMPC53FZ2HzZNJZGMe55bbu17R")

    print("=" * 70)
    return 0 if all_ok else 1

if __name__ == "__main__":
    sys.exit(main())
