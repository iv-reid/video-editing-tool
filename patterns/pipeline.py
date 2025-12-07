"""
Pipeline orchestration with idempotent steps and checkpointing.

This module implements the Pipeline pattern with checkpointing support,
allowing resumable execution and clear separation of concerns.
"""

import json
import hashlib
import logging
import shutil
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

from .config import PipelineConfig, SwapConfig, IdentifyConfig, SelectiveSwapConfig
from .engines import EngineFactory, FaceSwapEngine

logger = logging.getLogger(__name__)


class PipelineStep(ABC):
    """
    Abstract base for pipeline steps.

    Each step is idempotent: it checks for a checkpoint file
    and skips execution if the step was previously completed.
    """

    def __init__(self, name: str, checkpoint_dir: Optional[Path] = None):
        self.name = name
        self.checkpoint_dir = checkpoint_dir
        self._checkpoint_file: Optional[Path] = None

    @property
    def checkpoint_file(self) -> Optional[Path]:
        """Path to checkpoint file for this step."""
        if self.checkpoint_dir:
            return self.checkpoint_dir / f"{self.name}.done"
        return None

    def is_complete(self) -> bool:
        """Check if this step has been completed (checkpoint exists)."""
        if not self.checkpoint_file:
            return False
        return self.checkpoint_file.exists()

    def mark_complete(self) -> None:
        """Write checkpoint file to mark step as complete."""
        if self.checkpoint_file:
            # Ensure checkpoint directory exists
            self.checkpoint_file.parent.mkdir(parents=True, exist_ok=True)
            self.checkpoint_file.write_text(
                json.dumps({
                    "step": self.name,
                    "completed_at": datetime.now().isoformat(),
                })
            )
            logger.debug(f"Checkpoint written: {self.checkpoint_file}")

    @abstractmethod
    def execute(self, context: Dict[str, Any]) -> None:
        """
        Execute the step's logic.

        Args:
            context: Shared pipeline context (mutable)

        Raises:
            Exception: If step execution fails
        """
        pass

    def run(self, context: Dict[str, Any]) -> None:
        """
        Run the step with checkpoint support.

        Skips execution if checkpoint exists, otherwise executes
        and writes checkpoint on success.
        """
        if self.is_complete():
            logger.info(f"[{self.name}] Skipping (already complete)")
            return

        logger.info(f"[{self.name}] Starting...")
        try:
            self.execute(context)
            self.mark_complete()
            logger.info(f"[{self.name}] Completed successfully")
        except Exception as e:
            logger.error(f"[{self.name}] Failed: {e}")
            raise


class ValidateInputsStep(PipelineStep):
    """Validate that all input files and dependencies exist."""

    def __init__(self, config: SwapConfig, checkpoint_dir: Optional[Path] = None):
        super().__init__("validate_inputs", checkpoint_dir)
        self.config = config

    def execute(self, context: Dict[str, Any]) -> None:
        """
        Validate inputs.

        Preconditions:
            - source_image exists and is readable
            - target_video exists and is readable
            - weights_dir exists (for SimSwap)

        Raises:
            FileNotFoundError: If any required file is missing
            ValueError: If file extensions are unsupported
        """
        # Check source image
        if not self.config.source_image.exists():
            raise FileNotFoundError(
                f"Source image not found: {self.config.source_image}"
            )

        # Check target video
        if not self.config.target_video.exists():
            raise FileNotFoundError(
                f"Target video not found: {self.config.target_video}"
            )

        # Check weights dir for SimSwap
        if self.config.engine == "simswap" and self.config.weights_dir:
            if not self.config.weights_dir.exists():
                raise FileNotFoundError(
                    f"Weights directory not found: {self.config.weights_dir}. "
                    f"Download SimSwap checkpoints from GitHub."
                )

        # Validate extensions
        img_exts = {".jpg", ".jpeg", ".png", ".bmp"}
        if self.config.source_image.suffix.lower() not in img_exts:
            raise ValueError(
                f"Unsupported image format: {self.config.source_image.suffix}. "
                f"Supported: {img_exts}"
            )

        vid_exts = {".mp4", ".avi", ".mov", ".mkv"}
        if self.config.target_video.suffix.lower() not in vid_exts:
            raise ValueError(
                f"Unsupported video format: {self.config.target_video.suffix}. "
                f"Supported: {vid_exts}"
            )

        logger.info("Input validation passed")


class PrepareWorkingDirStep(PipelineStep):
    """Prepare temporary working directory for processing."""

    def __init__(self, temp_dir: Path, checkpoint_dir: Optional[Path] = None):
        super().__init__("prepare_working_dir", checkpoint_dir)
        self.temp_dir = temp_dir

    def execute(self, context: Dict[str, Any]) -> None:
        """
        Create and prepare temp directory.

        Side effects:
            - Creates temp_dir if it doesn't exist
            - Stores temp_dir in context
        """
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        context["temp_dir"] = self.temp_dir
        logger.info(f"Working directory prepared: {self.temp_dir}")


class RunEngineStep(PipelineStep):
    """Execute the face swap engine."""

    def __init__(
        self,
        engine: FaceSwapEngine,
        config: SwapConfig,
        checkpoint_dir: Optional[Path] = None
    ):
        super().__init__("run_engine", checkpoint_dir)
        self.engine = engine
        self.config = config

    def execute(self, context: Dict[str, Any]) -> None:
        """
        Run face swap engine.

        Side effects:
            - Writes output video to config.output_path
            - Updates context with output_path

        Raises:
            subprocess.CalledProcessError: If engine fails
            NotImplementedError: If engine requires GUI (ROOP)
        """
        # Ensure output directory exists
        self.config.output_path.parent.mkdir(parents=True, exist_ok=True)

        # Prepare engine options
        opts = {
            "model_size": self.config.model_size,
            "use_mask": self.config.use_mask,
        }
        if self.config.crop_size:
            opts["crop_size"] = self.config.crop_size

        # Execute swap
        self.engine.swap_video(
            source_image=self.config.source_image,
            target_video=self.config.target_video,
            out_path=self.config.output_path,
            **opts
        )

        context["output_path"] = self.config.output_path
        logger.info(f"Face swap completed: {self.config.output_path}")


class ExportManifestStep(PipelineStep):
    """Export run manifest for reproducibility."""

    def __init__(
        self,
        config: PipelineConfig,
        checkpoint_dir: Optional[Path] = None
    ):
        super().__init__("export_manifest", checkpoint_dir)
        self.config = config

    def execute(self, context: Dict[str, Any]) -> None:
        """
        Write run manifest JSON.

        Manifest includes:
            - Timestamp
            - Input files (with checksums)
            - Configuration
            - Output path
            - Git SHA (if available)

        Side effects:
            - Writes manifest JSON next to output video
        """
        manifest_path = self.config.swap.output_path.with_suffix(".manifest.json")

        manifest = {
            "timestamp": datetime.now().isoformat(),
            "engine": self.config.swap.engine,
            "source_image": str(self.config.swap.source_image),
            "target_video": str(self.config.swap.target_video),
            "output_path": str(self.config.swap.output_path),
            "model_size": self.config.swap.model_size,
            "source_image_sha256": self._file_checksum(self.config.swap.source_image),
            "target_video_sha256": self._file_checksum(self.config.swap.target_video),
            "git_sha": self._get_git_sha(),
        }

        manifest_path.write_text(json.dumps(manifest, indent=2))
        logger.info(f"Manifest written: {manifest_path}")

    @staticmethod
    def _file_checksum(path: Path) -> str:
        """Compute SHA256 checksum of a file."""
        sha256 = hashlib.sha256()
        with path.open("rb") as f:
            while chunk := f.read(8192):
                sha256.update(chunk)
        return sha256.hexdigest()

    @staticmethod
    def _get_git_sha() -> Optional[str]:
        """Get current git commit SHA, if available."""
        try:
            import subprocess
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except:
            return None


class CleanupStep(PipelineStep):
    """Clean up temporary files."""

    def __init__(self, temp_dir: Path, checkpoint_dir: Optional[Path] = None):
        super().__init__("cleanup", checkpoint_dir)
        self.temp_dir = temp_dir

    def execute(self, context: Dict[str, Any]) -> None:
        """
        Remove temporary files.

        Side effects:
            - Deletes temp_dir and contents
        """
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
            logger.info(f"Temporary files cleaned: {self.temp_dir}")


@dataclass
class PipelineRunner:
    """
    Orchestrates the complete face swap pipeline.

    Composes steps and manages execution with checkpointing,
    logging, and error handling.
    """

    config: PipelineConfig

    def build_steps(self, engine: FaceSwapEngine) -> List[PipelineStep]:
        """
        Build pipeline steps.

        Returns:
            List of PipelineStep instances in execution order
        """
        checkpoint_dir = self.config.checkpoint_dir if self.config.enable_checkpoints else None

        steps = [
            ValidateInputsStep(self.config.swap, checkpoint_dir),
            PrepareWorkingDirStep(self.config.temp_dir, checkpoint_dir),
            RunEngineStep(engine, self.config.swap, checkpoint_dir),
            ExportManifestStep(self.config, checkpoint_dir),
        ]

        if self.config.cleanup_temp:
            steps.append(CleanupStep(self.config.temp_dir, checkpoint_dir))

        return steps

    def run(self, engine: FaceSwapEngine) -> None:
        """
        Execute the pipeline.

        Args:
            engine: Face swap engine adapter

        Raises:
            Exception: If any step fails
        """
        if self.config.dry_run:
            logger.info("DRY RUN: Configuration validated, skipping execution")
            return

        context: Dict[str, Any] = {}
        steps = self.build_steps(engine)

        logger.info(f"Starting pipeline with {len(steps)} steps")

        for step in steps:
            step.run(context)

        logger.info("Pipeline completed successfully")
        if "output_path" in context:
            logger.info(f"Output: {context['output_path']}")


class ScanVideoFacesStep(PipelineStep):
    """Scan video and detect all faces."""

    def __init__(
        self,
        config: IdentifyConfig,
        checkpoint_dir: Optional[Path] = None
    ):
        super().__init__("scan_video_faces", checkpoint_dir)
        self.config = config

    def execute(self, context: Dict[str, Any]) -> None:
        """
        Scan video for faces and extract embeddings.

        Side effects:
            - Stores identities and metadata in context
        """
        from .face_tracker import FaceDetector, FaceClusterer, VideoFaceScanner

        # Initialize detector
        detector = FaceDetector(
            det_threshold=self.config.det_threshold
        )
        detector.prepare(ctx_id=0)  # Use GPU 0

        # Initialize clusterer
        clusterer = FaceClusterer(
            similarity_threshold=self.config.cluster_threshold
        )

        # Create scanner
        scanner = VideoFaceScanner(
            detector=detector,
            clusterer=clusterer,
            sample_rate=self.config.sample_rate
        )

        # Scan video
        identities, metadata = scanner.scan_video(
            video_path=self.config.target_video,
            min_frames=self.config.min_frames,
            max_frames=self.config.max_frames
        )

        # Store in context
        context["identities"] = identities
        context["scan_metadata"] = metadata

        logger.info(
            f"Face scan complete: {len(identities)} identities detected"
        )


class GeneratePreviewStep(PipelineStep):
    """Generate contact sheet and JSON manifest."""

    def __init__(
        self,
        config: IdentifyConfig,
        checkpoint_dir: Optional[Path] = None
    ):
        super().__init__("generate_preview", checkpoint_dir)
        self.config = config

    def execute(self, context: Dict[str, Any]) -> None:
        """
        Generate preview outputs.

        Preconditions:
            - context contains 'identities' and 'scan_metadata'

        Side effects:
            - Writes contact sheet and manifest JSON
            - Stores paths in context
        """
        from .preview_generator import ContactSheetGenerator, PreviewGenerator

        identities = context.get("identities", [])
        metadata = context.get("scan_metadata", {})

        if not identities:
            logger.warning("No identities to generate preview")
            return

        # Initialize generators
        contact_sheet_gen = ContactSheetGenerator(
            thumbnail_size=self.config.thumbnail_size,
            grid_cols=self.config.grid_cols
        )
        preview_gen = PreviewGenerator(contact_sheet_gen)

        # Generate preview
        video_name = self.config.target_video.stem
        contact_sheet_path, manifest_path = preview_gen.generate_preview(
            identities=identities,
            metadata=metadata,
            output_dir=self.config.output_dir,
            video_name=video_name
        )

        # Store in context
        context["contact_sheet_path"] = contact_sheet_path
        context["manifest_path"] = manifest_path

        logger.info(
            f"Preview generated:\n"
            f"  Contact sheet: {contact_sheet_path}\n"
            f"  Manifest: {manifest_path}"
        )


class SelectiveSwapStep(PipelineStep):
    """Execute selective face swapping based on manifest."""

    def __init__(
        self,
        config: SelectiveSwapConfig,
        engine: FaceSwapEngine,
        checkpoint_dir: Optional[Path] = None
    ):
        super().__init__("selective_swap", checkpoint_dir)
        self.config = config
        self.engine = engine

    def execute(self, context: Dict[str, Any]) -> None:
        """
        Run selective face swap based on manifest configuration.

        Side effects:
            - Writes output video to config.output_path
            - Updates context with output_path
        """
        from .preview_generator import IdentityManifest

        # Load manifest
        manifest = IdentityManifest.load(self.config.manifest_path)

        # Build swap map (identity_id -> source_image)
        swap_map: Dict[str, Path] = {}

        if self.config.mode == "single_source":
            # All selected faces use same source
            for entry in manifest.identities:
                if entry.swap:
                    swap_map[entry.id] = self.config.single_source
        else:
            # Multi-source mode - use mappings
            for mapping in self.config.mappings:
                if mapping.swap:
                    swap_map[mapping.identity_id] = mapping.source_image

        if not swap_map:
            raise ValueError(
                "No faces selected for swapping. "
                "Edit the manifest JSON to mark faces with swap=true"
            )

        logger.info(
            f"Selective swap: {len(swap_map)} identities to swap"
        )

        # Ensure output directory exists
        self.config.output_path.parent.mkdir(parents=True, exist_ok=True)

        # Execute selective swap
        # Note: This requires engine to support selective swapping
        # For now, we'll use the standard swap_video method
        # and rely on manifest frame filtering
        if hasattr(self.engine, 'swap_video_selective'):
            self.engine.swap_video_selective(
                target_video=self.config.target_video,
                swap_map=swap_map,
                manifest=manifest,
                out_path=self.config.output_path,
                manifest_path=self.config.manifest_path,
                model_size=self.config.model_size,
                use_mask=self.config.use_mask,
                id_thres=self.config.id_thres
            )
        else:
            # Fallback: For single identity swapping
            if len(swap_map) == 1:
                identity_id, source_image = list(swap_map.items())[0]
                logger.warning(
                    f"Engine doesn't support selective swapping. "
                    f"Swapping single identity: {identity_id}"
                )
                self.engine.swap_video(
                    source_image=source_image,
                    target_video=self.config.target_video,
                    out_path=self.config.output_path,
                    model_size=self.config.model_size,
                    use_mask=self.config.use_mask
                )
            else:
                raise NotImplementedError(
                    f"Engine {type(self.engine).__name__} doesn't support "
                    f"selective multi-face swapping yet. "
                    f"Please swap one identity at a time, or implement "
                    f"swap_video_selective method."
                )

        context["output_path"] = self.config.output_path
        logger.info(f"Selective swap completed: {self.config.output_path}")


@dataclass
class IdentifyPipelineRunner:
    """
    Pipeline runner for face identification workflow.

    This is a separate runner for the identify-only workflow
    that generates previews without performing swaps.
    """

    config: IdentifyConfig

    def build_steps(self, checkpoint_dir: Optional[Path] = None) -> List[PipelineStep]:
        """
        Build pipeline steps for identification.

        Returns:
            List of PipelineStep instances
        """
        steps = [
            ScanVideoFacesStep(self.config, checkpoint_dir),
            GeneratePreviewStep(self.config, checkpoint_dir),
        ]
        return steps

    def run(self, enable_checkpoints: bool = True) -> None:
        """
        Execute the identification pipeline.

        Args:
            enable_checkpoints: Enable checkpoint support
        """
        checkpoint_dir = Path("tmp/checkpoints") if enable_checkpoints else None

        context: Dict[str, Any] = {}
        steps = self.build_steps(checkpoint_dir)

        logger.info(f"Starting identify pipeline with {len(steps)} steps")

        for step in steps:
            step.run(context)

        logger.info("Identify pipeline completed successfully")
        if "manifest_path" in context:
            logger.info(
                f"\nNext steps:\n"
                f"1. Review: {context['manifest_path']}\n"
                f"2. Edit the JSON to mark faces for swapping (set swap=true)\n"
                f"3. Provide source_image paths for each identity\n"
                f"4. Run: python run_swap.py --mode selective --swap-config <manifest.json>"
            )
