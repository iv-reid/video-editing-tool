#!/usr/bin/env python3
"""
Download insightface antelope model manually.
"""

import urllib.request
import zipfile
from pathlib import Path
from tqdm import tqdm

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

def main():
    """Download antelope model."""
    print("=" * 70)
    print("Insightface Antelope Model Downloader")
    print("=" * 70)
    print()

    # Create directory
    models_dir = Path("SimSwap/insightface_func/models")
    models_dir.mkdir(parents=True, exist_ok=True)

    # Download URL (using HuggingFace mirror - GitHub link is broken)
    url = "https://huggingface.co/MonsterMMORPG/tools/resolve/main/antelopev2.zip"
    zip_path = models_dir / "antelopev2.zip"

    if zip_path.exists():
        print(f"[INFO] {zip_path} already exists, skipping download")
    else:
        try:
            download_url(url, zip_path)
        except Exception as e:
            print(f"[ERROR] Failed to download: {e}")
            print(f"[INFO] Please download manually from:")
            print(f"  {url}")
            return 1

    # Extract
    if (models_dir / "antelopev2").exists():
        print(f"[INFO] Antelopev2 model already extracted")
    else:
        extract_zip(zip_path, models_dir)
        zip_path.unlink()  # Clean up zip
        print(f"  [OK] Cleaned up zip file")

    # Symlink antelopev2 to antelope for compatibility
    antelope_link = models_dir / "antelope"
    antelopev2_dir = models_dir / "antelopev2"
    if not antelope_link.exists() and antelopev2_dir.exists():
        try:
            # Try symlink first
            antelope_link.symlink_to(antelopev2_dir, target_is_directory=True)
            print(f"  [OK] Created symlink: antelope -> antelopev2")
        except OSError:
            # If symlink fails (Windows permissions), create junction
            import subprocess
            subprocess.run(["mklink", "/J", str(antelope_link), str(antelopev2_dir)], shell=True, check=True)
            print(f"  [OK] Created junction: antelope -> antelopev2")

    print()
    print("=" * 70)
    print("[SUCCESS] Antelope model ready!")
    print("=" * 70)
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())
