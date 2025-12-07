"""
Test face detection with different threshold values.
Useful for diagnosing why faces might not be detected.
"""

import cv2
import sys
import os
from pathlib import Path

simswap_dir = Path("SimSwap").resolve()
sys.path.insert(0, str(simswap_dir))

def test_thresholds(video_or_image_path: str):
    """Test detection at multiple threshold levels."""
    
    original_dir = os.getcwd()
    os.chdir(simswap_dir)
    
    try:
        from insightface_func.face_detect_crop_multi import Face_detect_crop
        
        print(f"Testing file: {video_or_image_path}\n")
        
        # Test different thresholds
        thresholds = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
        
        for thresh in thresholds:
            print(f"Testing threshold: {thresh}")
            
            detector = Face_detect_crop(name='antelopev2', root='./insightface_func/models')
            detector.prepare(ctx_id=0, det_thresh=thresh, det_size=(640, 640), mode='None')
            
            # Load image or first video frame
            if video_or_image_path.lower().endswith(('.jpg', '.jpeg', '.png')):
                img = cv2.imread(video_or_image_path)
            else:
                cap = cv2.VideoCapture(video_or_image_path)
                ret, img = cap.read()
                cap.release()
                if not ret:
                    print("Failed to read video")
                    return
            
            result = detector.get(img, crop_size=224)
            
            if result:
                align_img_list, M_list = result
                num_faces = len(align_img_list) if align_img_list else 0
                print(f"  -> {num_faces} face(s) detected")
            else:
                print(f"  -> 0 faces detected")
        
    finally:
        os.chdir(original_dir)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_different_thresholds.py <video_or_image_path>")
        print("\nExample:")
        print("  python test_different_thresholds.py data/faces/adult.jpg")
        print("  python test_different_thresholds.py data/source_videos/family.mp4")
        sys.exit(1)
    
    test_thresholds(sys.argv[1])
