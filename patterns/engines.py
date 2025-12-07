"""
Engine adapters for face swap tools (ROOP, SimSwap).

This module implements the Ports & Adapters pattern, providing a unified
interface (FaceSwapEngine) with concrete adapters for each tool.
"""

import subprocess
import logging
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, Optional, Dict, Any

logger = logging.getLogger(__name__)


class FaceSwapEngine(Protocol):
    """
    Port (interface) for face swap engines.

    All adapters must implement this protocol to ensure
    compatibility with the pipeline runner.
    """

    def swap_video(
        self,
        source_image: Path,
        target_video: Path,
        out_path: Path,
        **opts: Any
    ) -> None:
        """
        Swap faces in a video.

        Args:
            source_image: Path to the face image to swap in
            target_video: Path to the target video
            out_path: Path where output should be saved
            **opts: Engine-specific options

        Raises:
            FileNotFoundError: If required files don't exist
            subprocess.CalledProcessError: If engine execution fails
            NotImplementedError: If operation is not supported
        """
        ...


@dataclass
class RoopAdapter:
    """
    Adapter for ROOP face swap engine.

    ROOP typically runs as a GUI application, so this adapter
    provides guidance for manual usage. Future versions may
    support headless operation if available.
    """

    roop_entry: Path
    python_bin: Path

    def swap_video(
        self,
        source_image: Path,
        target_video: Path,
        out_path: Path,
        **opts: Any
    ) -> None:
        """
        Launch ROOP GUI for face swapping.

        Note: ROOP currently requires GUI interaction. This method
        raises NotImplementedError with instructions for manual usage.

        Preconditions:
            - ROOP repository exists at self.roop_entry
            - Python environment has ROOP dependencies installed

        Raises:
            NotImplementedError: Always (GUI required)
        """
        msg = (
            f"ROOP runs via GUI. Launch manually:\n"
            f"  conda activate roop-env\n"
            f"  python {self.roop_entry}\n"
            f"Then:\n"
            f"  1. Load source face: {source_image}\n"
            f"  2. Load target video: {target_video}\n"
            f"  3. Click 'Swap'\n"
            f"  4. Export to: {out_path}"
        )
        logger.info(msg)
        raise NotImplementedError(msg)


@dataclass
class SimSwapAdapter:
    """
    Adapter for SimSwap face swap engine.

    SimSwap supports headless CLI operation, making it suitable
    for automated pipelines and batch processing.

    Supports both single-face and multi-face selective swapping.
    """

    script: Path
    cwd: Path
    python_bin: Path
    weights_dir: Optional[Path] = None

    def swap_video(
        self,
        source_image: Path,
        target_video: Path,
        out_path: Path,
        **opts: Any
    ) -> None:
        """
        Run SimSwap face swap via CLI.

        Preconditions:
            - SimSwap script exists at self.script
            - Model weights are available in weights directory
            - source_image and target_video exist
            - Python environment has SimSwap dependencies

        Args:
            source_image: Path to adult face image
            target_video: Path to childhood video
            out_path: Where to save swapped video
            **opts: Optional parameters:
                - model_size (int): 128, 256, 512, or 1024
                - use_mask (bool): Enable face masking
                - crop_size (int): Face crop size

        Raises:
            FileNotFoundError: If inputs don't exist
            subprocess.CalledProcessError: If SimSwap fails
        """
        # Validate inputs
        if not source_image.exists():
            raise FileNotFoundError(f"Source image not found: {source_image}")
        if not target_video.exists():
            raise FileNotFoundError(f"Target video not found: {target_video}")

        # Check script exists (handle relative path)
        script_path = self.script if self.script.is_absolute() else self.cwd / self.script
        if not script_path.exists():
            raise FileNotFoundError(f"SimSwap script not found: {script_path}")

        # Build command (using SimSwap's actual argument names)
        # Make paths absolute since SimSwap runs from SimSwap directory
        abs_target = target_video.resolve()
        abs_source = source_image.resolve()
        abs_output = out_path.resolve()

        # Determine crop size to select correct model
        crop_size = opts.get("crop_size") or opts.get("model_size", 224)

        # Select model based on crop size
        # 512 model: name="512", epoch="550000"
        # 224 model: name="people", epoch="latest"
        if crop_size >= 512:
            model_name = "512"
            model_epoch = "550000"
        else:
            model_name = "people"
            model_epoch = "latest"

        cmd = [
            str(self.python_bin),
            str(self.script),
            "--video_path", str(abs_target),
            "--pic_a_path", str(abs_source),
            "--output_path", str(abs_output),
            "--name", model_name,
            "--which_epoch", model_epoch,
        ]

        # Add ArcFace model path and checkpoints directory if weights_dir is provided
        if self.weights_dir:
            # Make paths relative to cwd (SimSwap directory) if possible
            try:
                weights_abs = self.weights_dir.resolve()
                cwd_abs = self.cwd.resolve()
                weights_rel = weights_abs.relative_to(cwd_abs)
                arcface_path = weights_rel / "arcface_model" / "arcface_checkpoint.tar"
                checkpoints_dir = weights_rel / "checkpoints"
            except ValueError:
                # weights_dir is not relative to cwd, use absolute paths
                arcface_path = self.weights_dir / "arcface_model" / "arcface_checkpoint.tar"
                checkpoints_dir = self.weights_dir / "checkpoints"
            cmd.extend(["--Arc_path", str(arcface_path)])
            cmd.extend(["--checkpoints_dir", str(checkpoints_dir)])

        # Add crop size parameter (already determined above for model selection)
        cmd.extend(["--crop_size", str(crop_size)])

        # Only add --use_mask if explicitly set to True
        if opts.get("use_mask"):
            cmd.append("--use_mask")

        # Log command
        logger.info(f"Running SimSwap: {' '.join(cmd)}")

        # Execute
        try:
            result = subprocess.run(
                cmd,
                cwd=self.cwd,
                check=True,
                capture_output=True,
                text=True
            )
            logger.info(f"SimSwap completed successfully")
            logger.debug(f"SimSwap output: {result.stdout}")
        except subprocess.CalledProcessError as e:
            logger.error(f"SimSwap failed: {e.stderr}")
            raise

    def swap_video_selective(
        self,
        target_video: Path,
        swap_map: Dict[str, Path],
        manifest: Any,
        out_path: Path,
        manifest_path: Optional[Path] = None,
        **opts: Any
    ) -> None:
        """
        Run selective multi-face swap using manifest.

        This method swaps only the faces identified in the swap_map,
        using the corresponding source images for each identity.

        Preconditions:
            - SimSwap multispecific script exists
            - Model weights are available
            - Source images and target video exist
            - Manifest contains identity frame mappings

        Args:
            target_video: Path to target video
            swap_map: Dict mapping identity_id -> source_image path
            manifest: IdentityManifest with face tracking data
            out_path: Where to save swapped video
            **opts: Optional parameters (model_size, use_mask, id_thres)

        Raises:
            FileNotFoundError: If inputs don't exist
            subprocess.CalledProcessError: If SimSwap fails
        """
        # Validate inputs
        if not target_video.exists():
            raise FileNotFoundError(f"Target video not found: {target_video}")

        for identity_id, source_img in swap_map.items():
            if not source_img.exists():
                raise FileNotFoundError(
                    f"Source image for {identity_id} not found: {source_img}"
                )

        # Create temp directory for multi-specific setup
        temp_dir = Path("tmp/multispecific")
        temp_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Prepare source and target images
            # SimSwap multispecific expects:
            # - SRC_*.jpg: Source faces (what to swap in)
            # - DST_*.jpg: Target identity references (who to replace)

            # For each identity in swap_map, we need:
            # 1. SRC image: The face to swap in (from swap_map)
            # 2. DST image: Representative face of the identity in video (from manifest)

            src_paths = []
            dst_paths = []

            for idx, (identity_id, source_image) in enumerate(swap_map.items()):
                # Find this identity in manifest
                identity_entry = None
                for entry in manifest.identities:
                    if entry.id == identity_id:
                        identity_entry = entry
                        break

                if not identity_entry:
                    logger.warning(
                        f"Identity {identity_id} not found in manifest, skipping"
                    )
                    continue

                # Copy source image as SRC
                src_file = temp_dir / f"SRC_{idx:03d}.jpg"
                shutil.copy(str(source_image), str(src_file))
                src_paths.append(src_file)

                # Extract full frame with face from video for DST
                # SimSwap needs full frames, not cropped thumbnails
                import cv2

                best_frame_idx = identity_entry.best_frame
                cap = cv2.VideoCapture(str(target_video))
                cap.set(cv2.CAP_PROP_POS_FRAMES, best_frame_idx)
                ret, frame = cap.read()
                cap.release()

                if ret and frame is not None:
                    dst_file = temp_dir / f"DST_{idx:03d}.jpg"
                    cv2.imwrite(str(dst_file), frame)
                    dst_paths.append(dst_file)
                else:
                    logger.warning(
                        f"Could not extract frame {best_frame_idx} for {identity_id}"
                    )
                    # Remove corresponding SRC since we don't have DST
                    src_file.unlink()
                    src_paths.pop()

            if not src_paths or not dst_paths:
                raise ValueError(
                    "No valid source/target pairs found. "
                    "Check that manifest thumbnails exist."
                )

            logger.info(
                f"Prepared {len(src_paths)} source/target pairs for selective swap"
            )

            # Build SimSwap multispecific command
            multispecific_script = self.cwd / "test_video_swap_multispecific.py"
            if not multispecific_script.exists():
                raise FileNotFoundError(
                    f"SimSwap multispecific script not found: {multispecific_script}"
                )

            abs_target = target_video.resolve()
            abs_output = out_path.resolve()

            # Use relative path since we'll run with cwd=self.cwd
            script_rel = "test_video_swap_multispecific.py"

            # Determine crop size early to select correct model
            crop_size = opts.get("crop_size", opts.get("model_size", 224))

            # Select model based on crop size
            # 512 model: name="512", epoch="550000"
            # 224 model: name="people", epoch="latest"
            if crop_size >= 512:
                model_name = "512"
                model_epoch = "550000"
            else:
                model_name = "people"
                model_epoch = "latest"

            cmd = [
                str(self.python_bin),
                script_rel,
                "--video_path", str(abs_target),
                "--multisepcific_dir", str(temp_dir.resolve()),
                "--output_path", str(abs_output),
                "--name", model_name,
                "--which_epoch", model_epoch,
            ]

            # Add ArcFace model path and checkpoints if weights_dir provided
            if self.weights_dir:
                logger.debug(f"weights_dir={self.weights_dir}, cwd={self.cwd}")
                # Make paths relative to cwd (SimSwap directory) if possible
                try:
                    weights_abs = self.weights_dir.resolve()
                    cwd_abs = self.cwd.resolve()
                    weights_rel = weights_abs.relative_to(cwd_abs)
                    arcface_path = weights_rel / "arcface_model" / "arcface_checkpoint.tar"
                    checkpoints_dir = weights_rel / "checkpoints"
                    logger.debug(f"Using relative paths: arcface={arcface_path}, checkpoints={checkpoints_dir}")
                except ValueError as e:
                    # weights_dir is not relative to cwd, use absolute paths
                    arcface_path = self.weights_dir / "arcface_model" / "arcface_checkpoint.tar"
                    checkpoints_dir = self.weights_dir / "checkpoints"
                    logger.debug(f"Using absolute paths (ValueError: {e}): arcface={arcface_path}, checkpoints={checkpoints_dir}")
                cmd.extend(["--Arc_path", str(arcface_path)])
                cmd.extend(["--checkpoints_dir", str(checkpoints_dir)])
            else:
                logger.warning("weights_dir is None - model paths not configured!")

            # Add crop size parameter (already determined above for model selection)
            cmd.extend(["--crop_size", str(crop_size)])

            # ID threshold for matching - CRITICAL for quality
            # Lower = stricter matching (only swap very similar faces)
            # Higher = looser matching (swap more faces, but less accurate)
            # Sweet spot is usually 0.12-0.15 for good quality
            id_thres = opts.get("id_thres", 0.12)
            cmd.extend(["--id_thres", str(id_thres)])

            # Use mask for better blending (requires parsing model)
            if opts.get("use_mask", False):
                cmd.append("--use_mask")

            # Temp results directory - use absolute path and create parent
            temp_results = temp_dir / "temp_results"
            temp_results.mkdir(parents=True, exist_ok=True)
            cmd.extend(["--temp_path", str(temp_results.resolve())])

            # Log command
            logger.info(f"Running SimSwap multispecific: {' '.join(cmd)}")

            # Execute
            result = subprocess.run(
                cmd,
                cwd=self.cwd,
                check=True,
                capture_output=True,
                text=True
            )
            logger.info(f"Selective swap completed successfully")
            logger.debug(f"SimSwap output: {result.stdout}")

        except subprocess.CalledProcessError as e:
            logger.error(f"SimSwap selective swap failed: {e.stderr}")
            raise
        finally:
            # Cleanup temp directory
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
                logger.debug(f"Cleaned up temp directory: {temp_dir}")


class EngineFactory:
    """
    Factory for creating face swap engine adapters.

    Uses the Factory pattern to instantiate the correct adapter
    based on engine name, isolating creation logic from business logic.
    """

    @staticmethod
    def create(name: str, ctx: Dict[str, Any]) -> FaceSwapEngine:
        """
        Create a face swap engine adapter.

        Args:
            name: Engine name ("roop" or "simswap")
            ctx: Context dictionary with engine-specific paths:
                For SimSwap:
                    - simswap_script: Path to SimSwap CLI script
                    - simswap_dir: SimSwap working directory
                    - python_bin: Python interpreter path
                    - weights_dir (optional): Model weights directory
                For ROOP:
                    - roop_entry: Path to ROOP run.py
                    - python_bin: Python interpreter path

        Returns:
            FaceSwapEngine adapter instance

        Raises:
            ValueError: If engine name is unknown
            KeyError: If required context keys are missing
        """
        if name == "simswap":
            return SimSwapAdapter(
                script=ctx["simswap_script"],
                cwd=ctx["simswap_dir"],
                python_bin=ctx["python_bin"],
                weights_dir=ctx.get("weights_dir"),
            )
        elif name == "roop":
            return RoopAdapter(
                roop_entry=ctx["roop_entry"],
                python_bin=ctx["python_bin"],
            )
        else:
            raise ValueError(
                f"Unknown engine: {name}. Supported engines: 'roop', 'simswap'"
            )
