import cv2
import sys
import os
from pathlib import Path

simswap_dir = Path("SimSwap").resolve()
sys.path.insert(0, str(simswap_dir))

original_dir = os.getcwd()
os.chdir(simswap_dir)

try:
    from insightface_func.face_detect_crop_multi import Face_detect_crop
    
    print("Loading detector...")
    detector = Face_detect_crop(name='antelopev2', root='./insightface_func/models')
    detector.prepare(ctx_id=0, det_thresh=0.3, det_size=(640, 640), mode='None')
    print("Detector loaded")
    
finally:
    os.chdir(original_dir)

video_path = "data/source_videos/demo_childhood.mp4"
cap = cv2.VideoCapture(video_path)

total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

print(f"\nVideo: {total_frames} frames, {width}x{height}")

test_frames = [0, total_frames // 2, total_frames - 1]
total_detections = 0

for frame_idx in test_frames:
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ret, frame = cap.read()
    
    if ret and frame is not None:
        result = detector.get(frame, crop_size=224)
        if result:
            align_img_list, M_list = result
            num_faces = len(align_img_list) if align_img_list else 0
            total_detections += num_faces
            print(f"Frame {frame_idx}: {num_faces} faces")
        else:
            print(f"Frame {frame_idx}: 0 faces")

cap.release()
print(f"\nTotal: {total_detections} faces across {len(test_frames)} frames")
