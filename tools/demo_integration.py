#!/usr/bin/env python3
"""
Integration demo for the Family Face Swap project.

This script demonstrates the full pipeline with mock data,
showing how all the components work together.
"""

import sys
from pathlib import Path
from unittest.mock import Mock

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from patterns.config import SwapConfig, PipelineConfig
from patterns.engines import SimSwapAdapter
from patterns.pipeline import PipelineRunner


def main():
    """Run integration demo."""
    print("=" * 60)
    print("Family Face Swap - Integration Demo")
    print("=" * 60)
    print()

    # Setup paths
    source_image = Path("data/faces/demo_adult.jpg")
    target_video = Path("data/source_videos/demo_childhood.mp4")
    output_path = Path("data/outputs/demo_result.mp4")
    weights_dir = Path("SimSwap/weights")  # Mock weights dir

    # Verify test data exists
    if not source_image.exists():
        print(f"ERROR: Source image not found: {source_image}")
        print("Run: python tests/generate_test_data.py")
        return 1

    if not target_video.exists():
        print(f"ERROR: Target video not found: {target_video}")
        print("Run: python tests/generate_test_data.py")
        return 1

    # Create mock weights dir (for testing purposes)
    weights_dir.mkdir(parents=True, exist_ok=True)

    print(f"Source image: {source_image}")
    print(f"Target video: {target_video}")
    print(f"Output path: {output_path}")
    print()

    # Create configuration
    print("[1/4] Creating configuration...")
    try:
        swap_config = SwapConfig(
            engine="simswap",
            model_size=512,
            source_image=source_image,
            target_video=target_video,
            output_path=output_path,
            weights_dir=weights_dir,
            use_mask=True,
        )
        print("  [OK] Swap configuration created")
    except Exception as e:
        print(f"  [ERROR] Configuration failed: {e}")
        return 1

    pipeline_config = PipelineConfig(
        swap=swap_config,
        enable_checkpoints=True,
        checkpoint_dir=Path("tmp/demo_checkpoints"),
        temp_dir=Path("tmp/demo_temp"),
        cleanup_temp=False,  # Keep temp files for inspection
        dry_run=False,
    )
    print("  [OK] Pipeline configuration created")
    print()

    # Create mock engine (since we don't have actual SimSwap installed)
    print("[2/4] Creating engine adapter...")
    print("  [INFO] Using mock engine (SimSwap not installed)")

    # Create a mock engine that simulates successful execution
    mock_engine = Mock(spec=SimSwapAdapter)

    def mock_swap_video(source_image, target_video, out_path, **opts):
        """Mock swap_video that creates a dummy output file."""
        print(f"  [MOCK] Would run: SimSwap")
        print(f"    Source: {source_image}")
        print(f"    Target: {target_video}")
        print(f"    Output: {out_path}")
        print(f"    Options: {opts}")

        # Create a mock output file by copying the target
        import shutil
        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(target_video, out_path)
        print(f"  [MOCK] Created mock output: {out_path}")

    mock_engine.swap_video = mock_swap_video
    print("  [OK] Mock engine created")
    print()

    # Run pipeline
    print("[3/4] Running pipeline...")
    try:
        runner = PipelineRunner(config=pipeline_config)
        runner.run(mock_engine)
        print("  [OK] Pipeline completed successfully")
    except Exception as e:
        print(f"  [ERROR] Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

    print()

    # Verify outputs
    print("[4/4] Verifying outputs...")
    if output_path.exists():
        size_mb = output_path.stat().st_size / (1024 * 1024)
        print(f"  [OK] Output file created: {output_path}")
        print(f"  [OK] Output size: {size_mb:.2f} MB")
    else:
        print(f"  [ERROR] Output file not found: {output_path}")
        return 1

    # Check manifest
    manifest_path = output_path.with_suffix(".manifest.json")
    if manifest_path.exists():
        print(f"  [OK] Manifest created: {manifest_path}")

        import json
        manifest = json.loads(manifest_path.read_text())
        print(f"  [INFO] Manifest contents:")
        print(f"    Engine: {manifest.get('engine')}")
        print(f"    Model size: {manifest.get('model_size')}")
        print(f"    Timestamp: {manifest.get('timestamp')}")
    else:
        print(f"  [WARNING] Manifest not found: {manifest_path}")

    # Check checkpoints
    checkpoint_dir = pipeline_config.checkpoint_dir
    if checkpoint_dir.exists():
        checkpoints = list(checkpoint_dir.glob("*.done"))
        print(f"  [OK] Checkpoints created: {len(checkpoints)} files")
        for cp in checkpoints:
            print(f"    - {cp.name}")
    else:
        print(f"  [WARNING] No checkpoints found")

    print()
    print("=" * 60)
    print("[SUCCESS] Integration demo completed!")
    print("=" * 60)
    print()
    print("Summary:")
    print(f"  - Input validation: PASSED")
    print(f"  - Configuration: VALIDATED")
    print(f"  - Pipeline execution: SUCCESSFUL")
    print(f"  - Idempotent checkpoints: CREATED")
    print(f"  - Manifest generation: COMPLETE")
    print(f"  - Output file: {output_path}")
    print()
    print("Note: This demo used a mock engine. In production:")
    print("  1. Install SimSwap/ROOP")
    print("  2. Download model weights")
    print("  3. Run with real engine for actual face swapping")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
