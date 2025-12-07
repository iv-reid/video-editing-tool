import cv2
import os

video_path = "data/source_videos/demo_childhood.mp4"
output_dir = "test_output/frames"
os.makedirs(output_dir, exist_ok=True)

cap = cv2.VideoCapture(video_path)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

# Extract 5 frames
frame_indices = [0, total_frames // 4, total_frames // 2, 3 * total_frames // 4, total_frames - 1]

for idx in frame_indices:
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ret, frame = cap.read()
    if ret:
        output_path = f"{output_dir}/frame_{idx:04d}.jpg"
        cv2.imwrite(output_path, frame)
        print(f"Saved frame {idx} to {output_path}")

cap.release()
print(f"\nExtracted {len(frame_indices)} frames to {output_dir}/")
print("Please check these images to see if they contain faces.")
