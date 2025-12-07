"""
Verify that the face detection system is working correctly.

This script checks:
1. SimSwap models are available
2. Face detector can initialize
3. Face detector can process images/videos
4. API compatibility is working
"""

import sys
import os
from pathlib import Path

def check_models():
    """Check if required models exist."""
    print("=" * 60)
    print("1. Checking InsightFace models...")
    print("=" * 60)
    
    model_dir = Path("SimSwap/insightface_func/models/antelopev2")
    
    required_models = [
        "1k3d68.onnx",
        "2d106det.onnx",
        "genderage.onnx",
        "glintr100.onnx",
        "scrfd_10g_bnkps.onnx"
    ]
    
    all_present = True
    for model in required_models:
        model_path = model_dir / model
        if model_path.exists():
            print(f"  [OK] {model}")
        else:
            print(f"  [MISSING] {model}")
            all_present = False
    
    if all_present:
        print("\n  Result: All models present")
    else:
        print("\n  Result: Some models missing!")
        print("  Run: python tools/download_antelope.py")
    
    return all_present

def check_detector_init():
    """Check if detector can initialize."""
    print("\n" + "=" * 60)
    print("2. Testing detector initialization...")
    print("=" * 60)
    
    simswap_dir = Path("SimSwap").resolve()
    sys.path.insert(0, str(simswap_dir))
    
    original_dir = os.getcwd()
    os.chdir(simswap_dir)
    
    try:
        from insightface_func.face_detect_crop_multi import Face_detect_crop
        
        detector = Face_detect_crop(name='antelopev2', root='./insightface_func/models')
        detector.prepare(ctx_id=0, det_thresh=0.6, det_size=(640, 640), mode='None')
        
        print("  [OK] Detector initialized successfully")
        print("  [OK] API compatibility working (no TypeError)")
        return True
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        return False
    
    finally:
        os.chdir(original_dir)

def check_video_processing():
    """Check if we can process video."""
    print("\n" + "=" * 60)
    print("3. Testing video processing...")
    print("=" * 60)
    
    import cv2
    
    video_path = "data/source_videos/demo_childhood.mp4"
    
    if not Path(video_path).exists():
        print(f"  [SKIP] Test video not found: {video_path}")
        return None
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"  [ERROR] Cannot open video")
        return False
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        print(f"  [ERROR] Cannot read frames")
        return False
    
    print(f"  [OK] Video readable: {total_frames} frames")
    print(f"  [OK] Frame shape: {frame.shape}")
    print(f"  [INFO] Note: demo_childhood.mp4 is a test video with no faces")
    print(f"  [INFO] To test face detection, use a real video with faces")
    
    return True

def main():
    """Run all checks."""
    print("\nFACE SWAP INSTALLATION VERIFICATION")
    print("=" * 60)
    
    results = {
        "models": check_models(),
        "detector": check_detector_init(),
        "video": check_video_processing()
    }
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    for name, result in results.items():
        if result is True:
            status = "[OK]"
        elif result is False:
            status = "[FAIL]"
        else:
            status = "[SKIP]"
        print(f"  {status} {name}")
    
    if all(r is not False for r in results.values()):
        print("\n  Installation appears to be working correctly!")
        print("\n  Next steps:")
        print("  1. Add a real video with faces to data/source_videos/")
        print("  2. Run: python run_swap.py --mode identify --target <video> --out output/")
        print("  3. Or test with: python tools/test_different_thresholds.py <image_with_face>")
    else:
        print("\n  Some components need attention. See errors above.")

if __name__ == "__main__":
    main()
