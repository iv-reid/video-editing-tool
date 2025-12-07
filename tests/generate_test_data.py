#!/usr/bin/env python3
"""
Generate test data for face swap testing.

Creates synthetic video and image files for testing without requiring
actual face data.
"""

import sys
import numpy as np
from pathlib import Path

try:
    import cv2
except ImportError:
    print("ERROR: OpenCV not installed")
    print("Install with: pip install opencv-python")
    sys.exit(1)

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("ERROR: Pillow not installed")
    print("Install with: pip install Pillow")
    sys.exit(1)


def create_test_face_image(output_path: Path, size: tuple = (512, 512)):
    """
    Create a synthetic face image for testing.

    Args:
        output_path: Where to save the image
        size: Image dimensions (width, height)
    """
    print(f"Creating test face image: {output_path}")

    # Create a simple face-like pattern
    img = Image.new('RGB', size, color=(240, 220, 200))
    draw = ImageDraw.Draw(img)

    # Draw a simple face
    cx, cy = size[0] // 2, size[1] // 2

    # Face outline (oval)
    face_bbox = [cx - 150, cy - 180, cx + 150, cy + 180]
    draw.ellipse(face_bbox, fill=(255, 220, 177), outline=(200, 170, 140), width=3)

    # Eyes
    left_eye = [cx - 70, cy - 50, cx - 30, cy - 20]
    right_eye = [cx + 30, cy - 50, cx + 70, cy - 20]
    draw.ellipse(left_eye, fill=(100, 100, 150), outline=(50, 50, 100), width=2)
    draw.ellipse(right_eye, fill=(100, 100, 150), outline=(50, 50, 100), width=2)

    # Pupils
    draw.ellipse([cx - 55, cy - 40, cx - 45, cy - 30], fill=(0, 0, 0))
    draw.ellipse([cx + 45, cy - 40, cx + 55, cy - 30], fill=(0, 0, 0))

    # Nose
    nose_points = [cx, cy - 10, cx - 15, cy + 30, cx + 15, cy + 30]
    draw.polygon(nose_points, fill=(230, 200, 170))

    # Mouth
    mouth = [cx - 50, cy + 50, cx + 50, cy + 80]
    draw.arc(mouth, start=0, end=180, fill=(180, 80, 80), width=3)

    # Add text label
    try:
        draw.text((10, 10), "TEST FACE", fill=(100, 100, 100))
    except:
        pass  # Font might not be available

    # Save
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)
    print(f"[OK] Created: {output_path}")


def create_test_video(
    output_path: Path,
    duration_sec: int = 3,
    fps: int = 30,
    resolution: tuple = (640, 480)
):
    """
    Create a synthetic video for testing.

    Args:
        output_path: Where to save the video
        duration_sec: Video duration in seconds
        fps: Frames per second
        resolution: Video resolution (width, height)
    """
    print(f"Creating test video: {output_path}")

    width, height = resolution
    total_frames = duration_sec * fps

    # Video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

    if not out.isOpened():
        print("ERROR: Could not open video writer")
        sys.exit(1)

    # Generate frames
    for frame_num in range(total_frames):
        # Create frame with changing background
        hue = int((frame_num / total_frames) * 180)
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:, :] = cv2.cvtColor(
            np.array([[[hue, 100, 200]]], dtype=np.uint8),
            cv2.COLOR_HSV2BGR
        )[0, 0]

        # Add moving circle (simulates motion)
        cx = int(width * 0.3 + (width * 0.4 * frame_num / total_frames))
        cy = height // 2
        cv2.circle(frame, (cx, cy), 50, (255, 255, 255), -1)
        cv2.circle(frame, (cx, cy), 50, (0, 0, 0), 2)

        # Add frame number
        cv2.putText(
            frame,
            f"Frame {frame_num + 1}/{total_frames}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

        # Add test label
        cv2.putText(
            frame,
            "TEST VIDEO",
            (width // 2 - 80, height - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2
        )

        out.write(frame)

    out.release()
    print(f"[OK] Created: {output_path} ({total_frames} frames, {duration_sec}s @ {fps}fps)")


def main():
    """Generate all test data."""
    print("=" * 50)
    print("Test Data Generator")
    print("=" * 50)
    print()

    # Create directories
    fixtures_dir = Path(__file__).parent / "fixtures"
    fixtures_dir.mkdir(parents=True, exist_ok=True)

    data_faces = Path("data/faces")
    data_videos = Path("data/source_videos")
    data_faces.mkdir(parents=True, exist_ok=True)
    data_videos.mkdir(parents=True, exist_ok=True)

    # Generate test files
    test_files = [
        # Fixtures for unit tests
        ("fixtures/test_face.jpg", "image", {"size": (512, 512)}),
        ("fixtures/test_face_small.jpg", "image", {"size": (256, 256)}),
        ("fixtures/test_video.mp4", "video", {"duration_sec": 2, "fps": 10}),
        ("fixtures/test_video_short.mp4", "video", {"duration_sec": 1, "fps": 10}),

        # Demo files for integration testing
        ("../data/faces/demo_adult.jpg", "image", {"size": (512, 512)}),
        ("../data/source_videos/demo_childhood.mp4", "video", {"duration_sec": 3, "fps": 30}),
    ]

    for relative_path, file_type, kwargs in test_files:
        output_path = fixtures_dir / relative_path

        if file_type == "image":
            create_test_face_image(output_path, **kwargs)
        elif file_type == "video":
            create_test_video(output_path, **kwargs)

    print()
    print("=" * 50)
    print("[SUCCESS] Test data generation complete!")
    print("=" * 50)
    print()
    print("Generated files:")
    print(f"  - Fixtures: tests/fixtures/")
    print(f"  - Demo face: data/faces/demo_adult.jpg")
    print(f"  - Demo video: data/source_videos/demo_childhood.mp4")
    print()


if __name__ == "__main__":
    main()
