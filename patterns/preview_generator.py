"""
Generate preview contact sheets and JSON manifests for face identification.

This module creates visual previews and editable JSON configurations
for multi-face swapping workflows.
"""

import json
import logging
import cv2
import numpy as np
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime

from .face_tracker import FaceIdentity

logger = logging.getLogger(__name__)


@dataclass
class IdentityManifestEntry:
    """
    Single identity entry in the manifest JSON.

    This is what users will edit to configure face swapping.
    """
    id: str
    face_count: int
    frame_indices: List[int]
    thumbnail_path: str
    avg_confidence: float
    first_frame: int
    last_frame: int
    best_frame: int  # Frame with highest confidence for this identity
    swap: bool = False
    source_image: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "face_count": self.face_count,
            "frame_indices": self.frame_indices,
            "thumbnail_path": self.thumbnail_path,
            "avg_confidence": round(self.avg_confidence, 3),
            "first_frame": self.first_frame,
            "last_frame": self.last_frame,
            "best_frame": self.best_frame,
            "swap": self.swap,
            "source_image": self.source_image
        }


@dataclass
class IdentityManifest:
    """Complete manifest for face swapping configuration."""
    video_path: str
    total_frames: int
    frames_analyzed: int
    sample_rate: int
    fps: float
    total_detections: int
    scan_timestamp: str
    identities: List[IdentityManifestEntry]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "video_path": self.video_path,
            "total_frames": self.total_frames,
            "frames_analyzed": self.frames_analyzed,
            "sample_rate": self.sample_rate,
            "fps": round(self.fps, 2),
            "total_detections": self.total_detections,
            "scan_timestamp": self.scan_timestamp,
            "unique_identities": len(self.identities),
            "identities": [entry.to_dict() for entry in self.identities]
        }

    def save(self, path: Path) -> None:
        """Save manifest to JSON file."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w') as f:
            json.dump(self.to_dict(), f, indent=2)
        logger.info(f"Manifest saved: {path}")

    @classmethod
    def load(cls, path: Path) -> "IdentityManifest":
        """Load manifest from JSON file."""
        with path.open('r') as f:
            data = json.load(f)

        identities = [
            IdentityManifestEntry(**entry)
            for entry in data["identities"]
        ]

        return cls(
            video_path=data["video_path"],
            total_frames=data["total_frames"],
            frames_analyzed=data["frames_analyzed"],
            sample_rate=data["sample_rate"],
            fps=data["fps"],
            total_detections=data["total_detections"],
            scan_timestamp=data["scan_timestamp"],
            identities=identities
        )


class ContactSheetGenerator:
    """
    Generate visual contact sheet of detected faces.

    Creates a grid layout with face thumbnails, ID labels, and statistics.
    """

    def __init__(
        self,
        thumbnail_size: int = 150,
        grid_cols: int = 4,
        padding: int = 10,
        bg_color: tuple = (240, 240, 240)
    ):
        """
        Initialize contact sheet generator.

        Args:
            thumbnail_size: Size of each face thumbnail (square)
            grid_cols: Number of columns in grid
            padding: Padding between thumbnails
            bg_color: Background color (BGR)
        """
        self.thumbnail_size = thumbnail_size
        self.grid_cols = grid_cols
        self.padding = padding
        self.bg_color = bg_color

    def generate(
        self,
        identities: List[FaceIdentity],
        output_path: Path,
        thumbnail_dir: Optional[Path] = None
    ) -> Dict[str, str]:
        """
        Generate contact sheet image.

        Args:
            identities: List of face identities
            output_path: Where to save contact sheet
            thumbnail_dir: Directory to save individual thumbnails

        Returns:
            Dictionary mapping identity IDs to thumbnail paths
        """
        if not identities:
            logger.warning("No identities to generate contact sheet")
            return {}

        logger.info(f"Generating contact sheet with {len(identities)} identities")

        # Calculate grid dimensions
        grid_rows = (len(identities) + self.grid_cols - 1) // self.grid_cols

        # Calculate canvas size
        cell_size = self.thumbnail_size + 2 * self.padding
        canvas_width = self.grid_cols * cell_size
        canvas_height = grid_rows * cell_size + 100  # Extra space for header

        # Create canvas
        canvas = np.full(
            (canvas_height, canvas_width, 3),
            self.bg_color,
            dtype=np.uint8
        )

        # Add header
        header_text = f"Detected Faces: {len(identities)} identities"
        cv2.putText(
            canvas,
            header_text,
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (0, 0, 0),
            2
        )

        # Add instructions
        instruction_text = "Edit the JSON file to select faces for swapping"
        cv2.putText(
            canvas,
            instruction_text,
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (100, 100, 100),
            1
        )

        # Create thumbnail directory if needed
        thumbnail_paths = {}
        if thumbnail_dir:
            thumbnail_dir.mkdir(parents=True, exist_ok=True)

        # Place each identity in grid
        header_offset = 100
        for idx, identity in enumerate(identities):
            row = idx // self.grid_cols
            col = idx % self.grid_cols

            # Calculate position
            x = col * cell_size + self.padding
            y = row * cell_size + self.padding + header_offset

            # Get thumbnail
            thumbnail = identity.thumbnail
            if thumbnail is None or thumbnail.size == 0:
                # Create placeholder
                thumbnail = np.full(
                    (self.thumbnail_size, self.thumbnail_size, 3),
                    (200, 200, 200),
                    dtype=np.uint8
                )
            else:
                # Resize to standard size
                thumbnail = cv2.resize(
                    thumbnail,
                    (self.thumbnail_size, self.thumbnail_size)
                )

            # Place thumbnail on canvas
            canvas[y:y+self.thumbnail_size, x:x+self.thumbnail_size] = thumbnail

            # Add identity ID label
            label_text = identity.id
            cv2.putText(
                canvas,
                label_text,
                (x, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (0, 0, 0),
                1
            )

            # Add frame count label
            count_text = f"{identity.face_count} frames"
            cv2.putText(
                canvas,
                count_text,
                (x, y + self.thumbnail_size + 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.35,
                (100, 100, 100),
                1
            )

            # Add confidence score
            conf_text = f"conf: {identity.avg_confidence:.2f}"
            cv2.putText(
                canvas,
                conf_text,
                (x, y + self.thumbnail_size + 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.3,
                (100, 100, 100),
                1
            )

            # Save individual thumbnail if requested
            if thumbnail_dir:
                thumb_path = thumbnail_dir / f"{identity.id}.jpg"
                cv2.imwrite(str(thumb_path), thumbnail)
                thumbnail_paths[identity.id] = str(thumb_path.relative_to(output_path.parent))

        # Save contact sheet
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output_path), canvas)
        logger.info(f"Contact sheet saved: {output_path}")

        return thumbnail_paths


class PreviewGenerator:
    """
    High-level preview generation orchestrator.

    Combines contact sheet and manifest generation into a single operation.
    """

    def __init__(self, contact_sheet_gen: ContactSheetGenerator):
        """
        Initialize preview generator.

        Args:
            contact_sheet_gen: Contact sheet generator instance
        """
        self.contact_sheet_gen = contact_sheet_gen

    def generate_preview(
        self,
        identities: List[FaceIdentity],
        metadata: Dict[str, Any],
        output_dir: Path,
        video_name: str
    ) -> Tuple[Path, Path]:
        """
        Generate both contact sheet and JSON manifest.

        Args:
            identities: List of detected identities
            metadata: Video scan metadata
            output_dir: Output directory
            video_name: Base name for output files

        Returns:
            Tuple of (contact_sheet_path, manifest_path)
        """
        output_dir.mkdir(parents=True, exist_ok=True)

        # Define output paths
        contact_sheet_path = output_dir / f"{video_name}_faces.jpg"
        manifest_path = output_dir / f"{video_name}_faces.json"
        thumbnail_dir = output_dir / "thumbnails"

        # Generate contact sheet
        thumbnail_paths = self.contact_sheet_gen.generate(
            identities,
            contact_sheet_path,
            thumbnail_dir
        )

        # Build manifest entries
        manifest_entries = []
        for identity in identities:
            # Use thumbnail path if available
            thumb_path = thumbnail_paths.get(identity.id, "")

            entry = IdentityManifestEntry(
                id=identity.id,
                face_count=identity.face_count,
                frame_indices=identity.frame_indices,
                thumbnail_path=thumb_path,
                avg_confidence=identity.avg_confidence,
                first_frame=identity.first_frame,
                last_frame=identity.last_frame,
                best_frame=identity.get_best_frame_index(),
                swap=False,
                source_image=None
            )
            manifest_entries.append(entry)

        # Create manifest
        manifest = IdentityManifest(
            video_path=metadata["video_path"],
            total_frames=metadata["total_frames"],
            frames_analyzed=metadata["frames_analyzed"],
            sample_rate=metadata["sample_rate"],
            fps=metadata["fps"],
            total_detections=metadata["total_detections"],
            scan_timestamp=datetime.now().isoformat(),
            identities=manifest_entries
        )

        # Save manifest
        manifest.save(manifest_path)

        logger.info(
            f"Preview generated: {len(identities)} identities\n"
            f"  Contact sheet: {contact_sheet_path}\n"
            f"  Manifest: {manifest_path}"
        )

        return contact_sheet_path, manifest_path
