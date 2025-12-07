"""
Debug script to examine face detection with SimSwap's detector.
"""

import cv2
import sys
import os
from pathlib import Path

# Add SimSwap to path
simswap_dir = Path("SimSwap").resolve()
sys.path.insert(0, str(simswap_dir))

def test_face_detection(video_path: str):
    """Test face detection on a video file."""

    # Change to SimSwap directory for model loading
    original_dir = os.getcwd()
    os.chdir(simswap_dir)

    try:
        from insightface_func.face_detect_crop_multi import Face_detect_crop

        print(f"Loading face detector...")
        detector = Face_detect_crop(
            name='antelopev2',
            root='./insightface_func/models'
        )

        detector.prepare(
            ctx_id=0,  # GPU
            det_thresh=0.3,
            det_size=(640, 640),
            mode='None'
        )
        print(f"✓ Face detector loaded successfully")

    finally:
        os.chdir(original_dir)

    # Open video
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"✗ Failed to open video: {video_path}")
        return

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    print(f"\nVideo info:")
    print(f"  Total frames: {total_frames}")
    print(f"  FPS: {fps}")
    print(f"  Resolution: {width}x{height}")

    # Test on several frames
    test_frames = [0, total_frames // 4, total_frames // 2, 3 * total_frames // 4, total_frames - 1]

    print(f"\nTesting face detection on {len(test_frames)} frames...")

    total_detections = 0

    for frame_idx in test_frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()

        if not ret:
            print(f"  Frame {frame_idx}: Failed to read")
            continue

        # Check frame is valid
        if frame is None or frame.size == 0:
            print(f"  Frame {frame_idx}: Empty frame")
            continue

        print(f"  Frame {frame_idx}: Shape {frame.shape}, dtype {frame.dtype}")

        # Try detection
        try:
            result = detector.get(frame, crop_size=224)

            if result is None:
                print(f"    → 0 faces detected (None result)")
            else:
                align_img_list, M_list = result
                num_faces = len(align_img_list) if align_img_list else 0
                total_detections += num_faces
                print(f"    → {num_faces} face(s) detected")

                if num_faces > 0:
                    # Save a sample detection
                    sample_path = f"test_output/debug_frame_{frame_idx}_face_0.jpg"
                    os.makedirs("test_output", exist_ok=True)
                    cv2.imwrite(sample_path, align_img_list[0])
                    print(f"    → Saved sample to {sample_path}")

        except Exception as e:
            print(f"    → Detection error: {e}")

    cap.release()

    print(f"\n{'='*60}")
    print(f"Total detections across {len(test_frames)} frames: {total_detections}")
    print(f"{'='*60}")

    if total_detections == 0:
        print("\n⚠ DIAGNOSIS:")
        print("  - Video file is readable")
        print("  - Face detector is loaded")
        print("  - But no faces detected in sample frames")
        print("\nPossible issues:")
        print("  1. Video might not contain faces")
        print("  2. Detection threshold (0.3) might still be too high")
        print("  3. Face detector model might need reinitialization")
        print("\nNext steps:")
        print("  - Try with a different video that definitely has faces")
        print("  - Lower threshold to 0.1")
        print("  - Check if video is corrupt")

if __name__ == "__main__":
    video_path = "data/source_videos/demo_childhood.mp4"

    if len(sys.argv) > 1:
        video_path = sys.argv[1]

    test_face_detection(video_path)
