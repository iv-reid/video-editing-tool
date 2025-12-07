#!/usr/bin/env python3
"""
Review and validate face identification manifests.

This utility helps users review the detected faces in a manifest JSON
and validate their swap configuration before running the selective swap.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any


def load_manifest(manifest_path: Path) -> Dict[str, Any]:
    """Load manifest JSON file."""
    if not manifest_path.exists():
        print(f"Error: Manifest not found: {manifest_path}")
        sys.exit(1)

    with manifest_path.open('r') as f:
        return json.load(f)


def print_summary(manifest: Dict[str, Any]) -> None:
    """Print overall manifest summary."""
    print("\n" + "=" * 70)
    print("FACE IDENTIFICATION SUMMARY")
    print("=" * 70)
    print(f"Video: {manifest['video_path']}")
    print(f"Total frames: {manifest['total_frames']}")
    print(f"Frames analyzed: {manifest['frames_analyzed']} (sample rate: {manifest['sample_rate']})")
    print(f"FPS: {manifest['fps']}")
    print(f"Total detections: {manifest['total_detections']}")
    print(f"Unique identities: {manifest['unique_identities']}")
    print(f"Scan timestamp: {manifest['scan_timestamp']}")
    print("=" * 70 + "\n")


def print_identities_table(identities: List[Dict[str, Any]]) -> None:
    """Print table of detected identities."""
    print("DETECTED IDENTITIES")
    print("-" * 110)
    print(f"{'ID':<15} {'Frames':<10} {'First':<10} {'Last':<10} {'Conf':<8} {'Swap?':<8} {'Source Image':<30}")
    print("-" * 110)

    for identity in identities:
        swap_status = "YES" if identity['swap'] else "NO"
        source_img = identity.get('source_image', '-') or '-'

        # Truncate source image path if too long
        if len(source_img) > 28:
            source_img = "..." + source_img[-25:]

        print(
            f"{identity['id']:<15} "
            f"{identity['face_count']:<10} "
            f"{identity['first_frame']:<10} "
            f"{identity['last_frame']:<10} "
            f"{identity['avg_confidence']:<8.3f} "
            f"{swap_status:<8} "
            f"{source_img:<30}"
        )

    print("-" * 110 + "\n")


def print_swap_summary(identities: List[Dict[str, Any]]) -> None:
    """Print summary of faces marked for swapping."""
    swap_identities = [i for i in identities if i['swap']]

    if not swap_identities:
        print("⚠ WARNING: No faces marked for swapping!")
        print("Edit the JSON manifest and set 'swap': true for identities you want to swap.\n")
        return

    print(f"FACES MARKED FOR SWAPPING: {len(swap_identities)}")
    print("-" * 70)

    for identity in swap_identities:
        source_img = identity.get('source_image', None)
        status = "✓ Ready" if source_img else "✗ Missing source_image"

        print(f"{identity['id']:<15} {status}")
        if source_img:
            print(f"                → {source_img}")

    print("-" * 70 + "\n")


def validate_manifest(manifest: Dict[str, Any]) -> List[str]:
    """
    Validate manifest for common issues.

    Returns:
        List of validation errors/warnings
    """
    errors = []
    identities = manifest['identities']

    # Check if any faces marked for swap
    swap_count = sum(1 for i in identities if i['swap'])
    if swap_count == 0:
        errors.append("No faces marked for swapping (set 'swap': true)")

    # Check source images for faces marked for swap
    for identity in identities:
        if identity['swap']:
            source_img = identity.get('source_image')
            if not source_img:
                errors.append(
                    f"{identity['id']}: Missing 'source_image' (required when swap=true)"
                )
            else:
                # Check if file exists
                source_path = Path(source_img)
                if not source_path.is_absolute():
                    # Try relative to manifest directory
                    manifest_dir = Path(manifest['video_path']).parent
                    source_path = manifest_dir / source_path

                if not source_path.exists():
                    errors.append(
                        f"{identity['id']}: Source image not found: {source_img}"
                    )

    return errors


def print_validation_results(errors: List[str]) -> None:
    """Print validation results."""
    if not errors:
        print("✓ VALIDATION PASSED")
        print("Manifest is ready for selective swapping.\n")
        return

    print("✗ VALIDATION ISSUES")
    print("-" * 70)
    for error in errors:
        print(f"  • {error}")
    print("-" * 70)
    print(f"\n{len(errors)} issue(s) found. Fix these before running selective swap.\n")


def print_next_steps(manifest_path: Path, manifest: Dict[str, Any]) -> None:
    """Print suggested next steps."""
    swap_count = sum(1 for i in manifest['identities'] if i['swap'])

    print("NEXT STEPS")
    print("-" * 70)

    if swap_count == 0:
        print("1. Edit the manifest JSON:")
        print(f"   {manifest_path}")
        print("\n2. For each identity you want to swap:")
        print('   - Set "swap": true')
        print('   - Provide "source_image": "path/to/adult_face.jpg"')
        print("\n3. Run selective swap:")
        print(f"   python run_swap.py --mode selective \\")
        print(f"     --target {manifest['video_path']} \\")
        print(f"     --swap-config {manifest_path} \\")
        print(f"     --out output/result.mp4")
    else:
        print("Run selective swap:")
        print(f"  python run_swap.py --mode selective \\")
        print(f"    --target {manifest['video_path']} \\")
        print(f"    --swap-config {manifest_path} \\")
        print(f"    --out output/result.mp4")

        print("\nOr use single source for all selected faces:")
        print(f"  python run_swap.py --mode selective \\")
        print(f"    --target {manifest['video_path']} \\")
        print(f"    --swap-config {manifest_path} \\")
        print(f"    --source data/faces/adult.jpg \\")
        print(f"    --out output/result.mp4")

    print("-" * 70 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Review and validate face identification manifests",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Review manifest
  python tools/review_faces.py data/outputs/video_faces.json

  # Review with detailed validation
  python tools/review_faces.py data/outputs/video_faces.json --validate
        """
    )

    parser.add_argument(
        "manifest",
        type=Path,
        help="Path to face identification manifest JSON"
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate manifest for swap readiness"
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Show detailed information"
    )

    args = parser.parse_args()

    # Load manifest
    manifest = load_manifest(args.manifest)

    # Print summary
    print_summary(manifest)

    # Print identities table
    print_identities_table(manifest['identities'])

    # Print swap summary
    print_swap_summary(manifest['identities'])

    # Validate if requested
    if args.validate:
        errors = validate_manifest(manifest)
        print_validation_results(errors)

        if errors:
            sys.exit(1)

    # Print next steps
    print_next_steps(args.manifest, manifest)


if __name__ == "__main__":
    main()
