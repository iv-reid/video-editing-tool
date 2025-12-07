"""
Configuration models using Pydantic for type safety and validation.

This module defines typed configuration contracts that ensure
valid inputs and provide clear error messages when validation fails.
"""

import os
from pathlib import Path
from typing import Literal, Optional, Dict, List
from pydantic import BaseModel, Field, field_validator, model_validator
from typing_extensions import Self


class SwapConfig(BaseModel):
    """
    Configuration for a single face swap operation.

    Validates all inputs before execution to fail fast with
    actionable error messages.
    """

    engine: Literal["roop", "simswap"] = Field(
        default="simswap",
        description="Face swap engine to use"
    )

    model_size: int = Field(
        default=512,
        ge=128,
        le=1024,
        description="Model resolution (128, 256, 512, or 1024)"
    )

    source_image: Path = Field(
        description="Path to adult face image"
    )

    target_video: Path = Field(
        description="Path to childhood video"
    )

    output_path: Path = Field(
        description="Path for output video"
    )

    weights_dir: Optional[Path] = Field(
        default=None,
        description="Directory containing model weights"
    )

    use_mask: bool = Field(
        default=False,
        description="Enable face masking for better blending (requires parsing model - download separately)"
    )

    crop_size: Optional[int] = Field(
        default=None,
        ge=64,
        le=1024,
        description="Face crop size for processing"
    )

    @field_validator("source_image", "target_video")
    @classmethod
    def validate_input_exists(cls, v: Path) -> Path:
        """Ensure input files exist."""
        if not v.exists():
            raise ValueError(f"Input file not found: {v}")
        return v

    @field_validator("model_size")
    @classmethod
    def validate_model_size(cls, v: int) -> int:
        """Ensure model size is valid for SimSwap."""
        if v not in [224, 256, 512, 1024]:
            raise ValueError(
                f"model_size must be 224, 256, 512, or 1024, got {v}"
            )
        return v

    @model_validator(mode='after')
    def validate_weights_dir_for_simswap(self) -> Self:
        """Ensure weights_dir is set when using SimSwap."""
        if self.engine == "simswap" and not self.weights_dir:
            raise ValueError(
                "weights_dir is required when engine='simswap'. "
                "Set SIMSWAP_WEIGHTS_DIR in .env or pass --weights-dir"
            )
        if self.weights_dir and not self.weights_dir.exists():
            raise ValueError(
                f"Weights directory not found: {self.weights_dir}. "
                f"Download SimSwap checkpoints and place them in this directory."
            )

        # For SimSwap, verify the actual checkpoint files exist
        if self.engine == "simswap" and self.weights_dir:
            arcface_path = self.weights_dir / "arcface_model" / "arcface_checkpoint.tar"
            checkpoints_path = self.weights_dir / "checkpoints" / "people"

            if not arcface_path.exists():
                raise ValueError(
                    f"ArcFace checkpoint not found at: {arcface_path}. "
                    f"Run: python download_simswap_weights.py"
                )
            if not checkpoints_path.exists():
                raise ValueError(
                    f"SimSwap checkpoints not found at: {checkpoints_path}. "
                    f"Run: python download_simswap_weights.py"
                )

        return self


class PipelineConfig(BaseModel):
    """
    Configuration for the entire pipeline execution.

    Includes swap config plus orchestration settings like
    checkpointing, logging, and performance tuning.
    """

    swap: SwapConfig = Field(
        description="Face swap operation configuration"
    )

    enable_checkpoints: bool = Field(
        default=True,
        description="Enable idempotent checkpointing for resumable runs"
    )

    checkpoint_dir: Path = Field(
        default=Path("tmp/checkpoints"),
        description="Directory for checkpoint files"
    )

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO",
        description="Logging verbosity"
    )

    log_file: Optional[Path] = Field(
        default=None,
        description="Log file path (if None, logs to console only)"
    )

    temp_dir: Path = Field(
        default=Path("tmp"),
        description="Directory for temporary files"
    )

    cleanup_temp: bool = Field(
        default=True,
        description="Clean up temporary files after successful completion"
    )

    dry_run: bool = Field(
        default=False,
        description="Validate configuration without executing pipeline"
    )

    @field_validator("checkpoint_dir", "temp_dir")
    @classmethod
    def ensure_dir_exists(cls, v: Path) -> Path:
        """Create directory if it doesn't exist."""
        v.mkdir(parents=True, exist_ok=True)
        return v


class EnvironmentConfig(BaseModel):
    """
    Environment-specific configuration loaded from .env files.

    This separates machine-specific settings (paths, GPUs)
    from logical configuration (swap parameters).
    """

    simswap_weights_dir: Path = Field(
        default=Path("SimSwap/weights"),
        description="SimSwap model weights directory"
    )

    simswap_dir: Path = Field(
        default=Path("SimSwap"),
        description="SimSwap repository directory"
    )

    roop_dir: Path = Field(
        default=Path("roop"),
        description="ROOP repository directory"
    )

    default_engine: Literal["roop", "simswap"] = Field(
        default="simswap",
        description="Default engine when not specified"
    )

    simswap_model_size: int = Field(
        default=512,
        description="Default SimSwap model size"
    )

    cuda_visible_devices: str = Field(
        default="0",
        description="GPU device(s) to use"
    )

    log_level: str = Field(
        default="INFO",
        description="Default log level"
    )

    log_dir: Path = Field(
        default=Path("logs"),
        description="Directory for log files"
    )

    output_dir: Path = Field(
        default=Path("data/outputs"),
        description="Default output directory"
    )

    temp_dir: Path = Field(
        default=Path("tmp"),
        description="Temporary files directory"
    )

    @classmethod
    def from_env(cls) -> "EnvironmentConfig":
        """
        Load configuration from environment variables.

        Reads from .env file (via python-dotenv) or system environment.
        Falls back to defaults for any missing values.
        """
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            # python-dotenv not installed, use system env only
            pass

        return cls(
            simswap_weights_dir=Path(os.getenv("SIMSWAP_WEIGHTS_DIR", "SimSwap/weights")),
            simswap_dir=Path(os.getenv("SIMSWAP_DIR", "SimSwap")),
            roop_dir=Path(os.getenv("ROOP_DIR", "roop")),
            default_engine=os.getenv("DEFAULT_ENGINE", "simswap"),
            simswap_model_size=int(os.getenv("SIMSWAP_MODEL_SIZE", "512")),
            cuda_visible_devices=os.getenv("CUDA_VISIBLE_DEVICES", "0"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            log_dir=Path(os.getenv("LOG_DIR", "logs")),
            output_dir=Path(os.getenv("OUTPUT_DIR", "data/outputs")),
            temp_dir=Path(os.getenv("TEMP_DIR", "tmp")),
        )

    def setup_cuda(self) -> None:
        """Apply CUDA device configuration to environment."""
        os.environ["CUDA_VISIBLE_DEVICES"] = self.cuda_visible_devices


class IdentifyConfig(BaseModel):
    """
    Configuration for face identification workflow.

    Settings for detecting and clustering faces in videos.
    """

    target_video: Path = Field(
        description="Path to video for face identification"
    )

    output_dir: Path = Field(
        description="Directory for preview outputs (contact sheet + JSON)"
    )

    det_threshold: float = Field(
        default=0.6,
        ge=0.1,
        le=1.0,
        description="Face detection confidence threshold"
    )

    cluster_threshold: float = Field(
        default=0.4,
        ge=0.1,
        le=1.0,
        description="Face clustering similarity threshold (cosine similarity)"
    )

    min_frames: int = Field(
        default=5,
        ge=1,
        description="Minimum frames for an identity to be included"
    )

    sample_rate: int = Field(
        default=3,
        ge=1,
        description="Process every Nth frame (lower=better coverage, slower)"
    )

    max_frames: Optional[int] = Field(
        default=None,
        description="Maximum frames to process (None = all)"
    )

    thumbnail_size: int = Field(
        default=150,
        ge=50,
        le=500,
        description="Size of face thumbnails in contact sheet"
    )

    grid_cols: int = Field(
        default=4,
        ge=1,
        le=10,
        description="Number of columns in contact sheet grid"
    )

    @field_validator("target_video")
    @classmethod
    def validate_video_exists(cls, v: Path) -> Path:
        """Ensure video exists."""
        if not v.exists():
            raise ValueError(f"Video not found: {v}")
        return v


class SelectiveSwapMapping(BaseModel):
    """
    Mapping of identity ID to source face image.

    Used in selective swapping to map specific identities
    to specific source faces.
    """

    identity_id: str = Field(
        description="Identity ID from face scan"
    )

    source_image: Path = Field(
        description="Path to source face image for this identity"
    )

    swap: bool = Field(
        default=True,
        description="Whether to swap this identity"
    )

    @field_validator("source_image")
    @classmethod
    def validate_source_exists(cls, v: Path) -> Path:
        """Ensure source image exists."""
        if not v.exists():
            raise ValueError(f"Source image not found: {v}")
        return v


class SelectiveSwapConfig(BaseModel):
    """
    Configuration for selective multi-face swapping.

    Supports two modes:
    1. Single source: All selected faces → same source
    2. Multi-source: Each identity → specific source
    """

    target_video: Path = Field(
        description="Path to target video"
    )

    manifest_path: Path = Field(
        description="Path to face identification manifest JSON"
    )

    output_path: Path = Field(
        description="Path for output video"
    )

    mode: Literal["single_source", "multi_source"] = Field(
        default="single_source",
        description="Swapping mode"
    )

    single_source: Optional[Path] = Field(
        default=None,
        description="Single source image (for single_source mode)"
    )

    mappings: Optional[List[SelectiveSwapMapping]] = Field(
        default=None,
        description="Identity → source mappings (for multi_source mode)"
    )

    weights_dir: Optional[Path] = Field(
        default=None,
        description="Directory containing model weights"
    )

    model_size: int = Field(
        default=512,
        description="Model resolution (512 recommended for quality)"
    )

    use_mask: bool = Field(
        default=False,
        description="Enable face masking for natural blending (requires parsing model - download separately)"
    )

    id_thres: float = Field(
        default=0.12,
        description="ID threshold for face matching (lower=stricter)"
    )

    @field_validator("target_video", "manifest_path")
    @classmethod
    def validate_input_exists(cls, v: Path) -> Path:
        """Ensure input files exist."""
        if not v.exists():
            raise ValueError(f"Input file not found: {v}")
        return v

    @model_validator(mode='after')
    def validate_mode_requirements(self) -> Self:
        """Validate mode-specific requirements."""
        if self.mode == "single_source":
            if not self.single_source:
                raise ValueError(
                    "single_source is required when mode='single_source'"
                )
            if not self.single_source.exists():
                raise ValueError(
                    f"Source image not found: {self.single_source}"
                )
        elif self.mode == "multi_source":
            if not self.mappings:
                raise ValueError(
                    "mappings is required when mode='multi_source'"
                )

        return self

    @classmethod
    def from_manifest(
        cls,
        manifest_path: Path,
        target_video: Path,
        output_path: Path,
        single_source: Optional[Path] = None,
        weights_dir: Optional[Path] = None,
        model_size: Optional[int] = None,
        use_mask: Optional[bool] = None,
        id_thres: Optional[float] = None
    ) -> "SelectiveSwapConfig":
        """
        Create config from manifest JSON.

        Args:
            manifest_path: Path to face manifest JSON
            target_video: Path to target video
            output_path: Path for output video
            single_source: Optional single source for all faces
            weights_dir: Optional weights directory

        Returns:
            SelectiveSwapConfig instance
        """
        # Load manifest
        from .preview_generator import IdentityManifest
        manifest = IdentityManifest.load(manifest_path)

        # Determine mode and build mappings
        if single_source:
            # Single source mode
            mode = "single_source"
            mappings = None
        else:
            # Multi-source mode - build from manifest
            mode = "multi_source"
            mappings = []

            for entry in manifest.identities:
                if entry.swap and entry.source_image:
                    mapping = SelectiveSwapMapping(
                        identity_id=entry.id,
                        source_image=Path(entry.source_image),
                        swap=True
                    )
                    mappings.append(mapping)

            if not mappings:
                raise ValueError(
                    "No faces marked for swapping in manifest. "
                    "Edit the JSON to set swap=true and provide source_image paths."
                )

        # Build config dict with optional overrides
        config_dict = {
            "target_video": target_video,
            "manifest_path": manifest_path,
            "output_path": output_path,
            "mode": mode,
            "single_source": single_source,
            "mappings": mappings,
            "weights_dir": weights_dir
        }

        # Add optional parameters if provided
        if model_size is not None:
            config_dict["model_size"] = model_size
        if use_mask is not None:
            config_dict["use_mask"] = use_mask
        if id_thres is not None:
            config_dict["id_thres"] = id_thres

        return cls(**config_dict)
