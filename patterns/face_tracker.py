"""
Face detection, tracking, and identity clustering for multi-face swapping.

This module provides functionality to:
1. Detect faces in video frames using InsightFace
2. Extract face embeddings for identity recognition
3. Cluster faces by identity across frames
4. Track face appearances throughout the video
"""

import logging
import numpy as np
import cv2
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Set
from collections import defaultdict
import sys

logger = logging.getLogger(__name__)


@dataclass
class FaceDetection:
    """Single face detection in a frame."""
    frame_idx: int
    bbox: np.ndarray  # [x1, y1, x2, y2]
    landmarks: np.ndarray  # 5 facial landmarks
    embedding: np.ndarray  # Face embedding vector
    confidence: float
    face_image: Optional[np.ndarray] = None  # Cropped face image


@dataclass
class FaceIdentity:
    """A unique person tracked across multiple frames."""
    id: str
    detections: List[FaceDetection] = field(default_factory=list)
    representative_embedding: Optional[np.ndarray] = None
    thumbnail: Optional[np.ndarray] = None

    @property
    def face_count(self) -> int:
        """Number of frames this identity appears in."""
        return len(self.detections)

    @property
    def frame_indices(self) -> List[int]:
        """Frame indices where this identity appears."""
        return sorted([d.frame_idx for d in self.detections])

    @property
    def first_frame(self) -> int:
        """First frame where this identity appears."""
        return min(self.frame_indices) if self.detections else -1

    @property
    def last_frame(self) -> int:
        """Last frame where this identity appears."""
        return max(self.frame_indices) if self.detections else -1

    @property
    def avg_confidence(self) -> float:
        """Average detection confidence across all appearances."""
        if not self.detections:
            return 0.0
        return float(np.mean([d.confidence for d in self.detections]))

    def get_best_thumbnail(self) -> Optional[np.ndarray]:
        """Get the best face image for thumbnail (highest confidence)."""
        if not self.detections:
            return None
        best_det = max(self.detections, key=lambda d: d.confidence)
        return best_det.face_image

    def get_best_frame_index(self) -> int:
        """Get frame index with highest confidence detection."""
        if not self.detections:
            return -1
        best_det = max(self.detections, key=lambda d: d.confidence)
        return best_det.frame_idx


class FaceDetector:
    """
    Detect and extract faces from video frames using InsightFace.

    Wraps InsightFace's detection models to provide a clean interface
    for face detection and embedding extraction.
    """

    def __init__(
        self,
        model_name: str = "antelopev2",
        det_size: Tuple[int, int] = (640, 640),
        det_threshold: float = 0.6
    ):
        """
        Initialize face detector.

        Args:
            model_name: InsightFace model name
            det_size: Detection input size
            det_threshold: Minimum confidence for detections
        """
        self.model_name = model_name
        self.det_size = det_size
        self.det_threshold = det_threshold
        self.app = None

    def prepare(self, ctx_id: int = 0) -> None:
        """
        Load and prepare the detection model.

        Args:
            ctx_id: GPU device ID (-1 for CPU)
        """
        try:
            # Use SimSwap's working face detector
            import os
            simswap_dir = Path("SimSwap").resolve()
            sys.path.insert(0, str(simswap_dir))

            # Save current directory and change to SimSwap dir
            original_dir = os.getcwd()
            os.chdir(simswap_dir)

            try:
                from insightface_func.face_detect_crop_multi import Face_detect_crop

                self.app = Face_detect_crop(
                    name=self.model_name,
                    root='./insightface_func/models'
                )
                self.app.prepare(
                    ctx_id=ctx_id,
                    det_thresh=self.det_threshold,
                    det_size=self.det_size,
                    mode='None'
                )

                # Access ArcFace for embeddings
                # Access the recognition model from the detector
                if 'recognition' in self.app.models:
                    self.arcface_model = self.app.models['recognition']
                else:
                    self.arcface_model = None
                    logger.warning("ArcFace model not available - clustering may be less accurate")

                logger.info(f"Face detector initialized: {self.model_name}")
            finally:
                # Restore original directory
                os.chdir(original_dir)

        except Exception as e:
            logger.error(f"Failed to initialize face detector: {e}")
            raise

    def detect_faces(
        self,
        frame: np.ndarray,
        frame_idx: int,
        crop_size: int = 224
    ) -> List[FaceDetection]:
        """
        Detect all faces in a frame.

        Args:
            frame: Input frame (BGR image)
            frame_idx: Frame index in video
            crop_size: Size for face cropping

        Returns:
            List of face detections
        """
        if self.app is None:
            raise RuntimeError("Face detector not prepared. Call prepare() first.")

        # Detect faces using SimSwap's detector
        result = self.app.get(frame, crop_size)

        if result is None:
            return []

        align_img_list, M_list = result

        detections = []
        for idx, align_img in enumerate(align_img_list):
            # Get face embedding if ArcFace is available
            if self.arcface_model and align_img is not None:
                # Convert to RGB and normalize for ArcFace
                import cv2
                align_img_rgb = cv2.cvtColor(align_img, cv2.COLOR_BGR2RGB)
                embedding = self.arcface_model.get_feat(align_img_rgb)
                # Flatten to 1D array if needed (ArcFace returns (1, 512))
                if embedding.ndim > 1:
                    embedding = embedding.flatten()
            else:
                # Use image-based embedding (simpler but less accurate)
                embedding = align_img.flatten()[:512] if align_img is not None else np.zeros(512)

            # Store the aligned face image
            face_img = align_img if align_img is not None else None

            detection = FaceDetection(
                frame_idx=frame_idx,
                bbox=np.array([0, 0, crop_size, crop_size]),
                landmarks=np.zeros((5, 2)),
                embedding=embedding,
                confidence=0.9,
                face_image=face_img
            )
            detections.append(detection)

        return detections


class FaceClusterer:
    """
    Cluster face detections by identity using embedding similarity.

    Uses cosine similarity between face embeddings and a simple
    threshold-based clustering approach.
    """

    def __init__(self, similarity_threshold: float = 0.4):
        """
        Initialize clusterer.

        Args:
            similarity_threshold: Minimum cosine similarity to consider same identity
                                 (lower = stricter, higher = more lenient)
        """
        self.similarity_threshold = similarity_threshold

    def cluster_faces(
        self,
        detections: List[FaceDetection],
        min_frames: int = 5
    ) -> List[FaceIdentity]:
        """
        Cluster face detections into identities.

        Args:
            detections: All face detections from video
            min_frames: Minimum number of frames for an identity to be included

        Returns:
            List of identified persons with their detections
        """
        if not detections:
            return []

        logger.info(f"Clustering {len(detections)} face detections...")

        # Group detections into clusters
        clusters: List[List[FaceDetection]] = []

        for detection in detections:
            # Find best matching cluster
            best_cluster_idx = -1
            best_similarity = -1.0

            for cluster_idx, cluster in enumerate(clusters):
                # Compute average embedding of cluster
                cluster_embedding = np.mean(
                    [d.embedding for d in cluster],
                    axis=0
                )

                # Compute cosine similarity
                similarity = self._cosine_similarity(
                    detection.embedding,
                    cluster_embedding
                )

                if similarity > best_similarity:
                    best_similarity = similarity
                    best_cluster_idx = cluster_idx

            # Add to existing cluster or create new one
            if best_similarity >= self.similarity_threshold:
                clusters[best_cluster_idx].append(detection)
            else:
                clusters.append([detection])

        logger.info(f"Found {len(clusters)} unique identities")

        # Convert clusters to FaceIdentity objects
        identities = []
        identity_id = 0

        for cluster in clusters:
            # Filter out clusters with too few frames
            if len(cluster) < min_frames:
                logger.debug(
                    f"Skipping identity with only {len(cluster)} frames "
                    f"(min: {min_frames})"
                )
                continue

            # Compute representative embedding (mean)
            rep_embedding = np.mean(
                [d.embedding for d in cluster],
                axis=0
            )

            identity = FaceIdentity(
                id=f"identity_{identity_id}",
                detections=cluster,
                representative_embedding=rep_embedding
            )

            # Set thumbnail to best quality face
            identity.thumbnail = identity.get_best_thumbnail()

            identities.append(identity)
            identity_id += 1

        # Sort by first appearance
        identities.sort(key=lambda i: i.first_frame)

        logger.info(
            f"Clustered into {len(identities)} identities "
            f"(filtered by min_frames={min_frames})"
        )

        return identities

    @staticmethod
    def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        """
        Compute cosine similarity between two vectors.

        Args:
            a, b: Embedding vectors

        Returns:
            Cosine similarity in range [-1, 1]
        """
        # Normalize
        a_norm = a / (np.linalg.norm(a) + 1e-8)
        b_norm = b / (np.linalg.norm(b) + 1e-8)

        # Dot product
        return float(np.dot(a_norm, b_norm))


class VideoFaceScanner:
    """
    Scan a video and detect/track all faces across frames.

    Combines FaceDetector and FaceClusterer to provide a complete
    pipeline for face identification in videos.
    """

    def __init__(
        self,
        detector: FaceDetector,
        clusterer: FaceClusterer,
        sample_rate: int = 5
    ):
        """
        Initialize video scanner.

        Args:
            detector: Face detector instance
            clusterer: Face clusterer instance
            sample_rate: Process every Nth frame (1 = all frames)
        """
        self.detector = detector
        self.clusterer = clusterer
        self.sample_rate = sample_rate

    def scan_video(
        self,
        video_path: Path,
        min_frames: int = 5,
        max_frames: Optional[int] = None
    ) -> Tuple[List[FaceIdentity], Dict[str, any]]:
        """
        Scan video and identify all faces.

        Args:
            video_path: Path to video file
            min_frames: Minimum frames for an identity
            max_frames: Maximum frames to process (None = all)

        Returns:
            Tuple of (identities, metadata)
        """
        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        logger.info(f"Scanning video: {video_path}")
        logger.info(f"Sample rate: {self.sample_rate} (every {self.sample_rate}th frame)")

        # Open video
        cap = cv2.VideoCapture(str(video_path))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)

        logger.info(f"Video: {total_frames} frames @ {fps:.2f} FPS")

        # Collect all detections
        all_detections: List[FaceDetection] = []
        frame_idx = 0
        frames_analyzed = 0

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                # Check max frames limit
                if max_frames and frame_idx >= max_frames:
                    break

                # Sample frames
                if frame_idx % self.sample_rate == 0:
                    detections = self.detector.detect_faces(frame, frame_idx)
                    all_detections.extend(detections)
                    frames_analyzed += 1

                    if frames_analyzed % 10 == 0:
                        logger.info(
                            f"Processed {frames_analyzed} frames "
                            f"(frame {frame_idx}/{total_frames}), "
                            f"found {len(all_detections)} faces"
                        )

                frame_idx += 1

        finally:
            cap.release()

        logger.info(
            f"Scan complete: {frames_analyzed} frames analyzed, "
            f"{len(all_detections)} total face detections"
        )

        # Cluster faces into identities
        identities = self.clusterer.cluster_faces(all_detections, min_frames)

        # Build metadata
        metadata = {
            "video_path": str(video_path),
            "total_frames": total_frames,
            "frames_analyzed": frames_analyzed,
            "sample_rate": self.sample_rate,
            "fps": fps,
            "total_detections": len(all_detections),
            "unique_identities": len(identities)
        }

        return identities, metadata
