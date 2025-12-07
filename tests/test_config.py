"""
Unit tests for config module.

Tests Pydantic models, validation, and environment configuration.
"""

import os
import pytest
from pathlib import Path
from pydantic import ValidationError

from patterns.config import SwapConfig, PipelineConfig, EnvironmentConfig


class TestSwapConfig:
    """Test SwapConfig model validation."""

    def test_valid_config_creation(self, tmp_path):
        """Test creating a valid SwapConfig."""
        # Create mock files
        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        weights_dir = tmp_path / "weights"

        source_image.write_text("mock image")
        target_video.write_text("mock video")
        weights_dir.mkdir()

        config = SwapConfig(
            engine="simswap",
            model_size=512,
            source_image=source_image,
            target_video=target_video,
            output_path=tmp_path / "output.mp4",
            weights_dir=weights_dir,
        )

        assert config.engine == "simswap"
        assert config.model_size == 512
        assert config.source_image == source_image
        assert config.target_video == target_video

    def test_invalid_model_size(self, tmp_path):
        """Test that invalid model size raises ValidationError."""
        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        source_image.write_text("mock")
        target_video.write_text("mock")

        with pytest.raises(ValidationError) as exc_info:
            SwapConfig(
                engine="simswap",
                model_size=300,  # Invalid: not in [128, 256, 512, 1024]
                source_image=source_image,
                target_video=target_video,
                output_path=tmp_path / "output.mp4",
                weights_dir=tmp_path,
            )

        assert "model_size must be 128, 256, 512, or 1024" in str(exc_info.value)

    def test_missing_source_image(self, tmp_path):
        """Test that missing source image raises ValidationError."""
        target_video = tmp_path / "video.mp4"
        target_video.write_text("mock")

        with pytest.raises(ValidationError) as exc_info:
            SwapConfig(
                engine="simswap",
                model_size=512,
                source_image=tmp_path / "nonexistent.jpg",
                target_video=target_video,
                output_path=tmp_path / "output.mp4",
                weights_dir=tmp_path,
            )

        assert "Input file not found" in str(exc_info.value)

    def test_missing_target_video(self, tmp_path):
        """Test that missing target video raises ValidationError."""
        source_image = tmp_path / "face.jpg"
        source_image.write_text("mock")

        with pytest.raises(ValidationError) as exc_info:
            SwapConfig(
                engine="simswap",
                model_size=512,
                source_image=source_image,
                target_video=tmp_path / "nonexistent.mp4",
                output_path=tmp_path / "output.mp4",
                weights_dir=tmp_path,
            )

        assert "Input file not found" in str(exc_info.value)

    def test_simswap_requires_weights_dir(self, tmp_path):
        """Test that SimSwap engine requires weights_dir."""
        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        source_image.write_text("mock")
        target_video.write_text("mock")

        with pytest.raises(ValidationError) as exc_info:
            SwapConfig(
                engine="simswap",
                model_size=512,
                source_image=source_image,
                target_video=target_video,
                output_path=tmp_path / "output.mp4",
                weights_dir=None,  # Missing weights_dir
            )

        assert "weights_dir is required when engine='simswap'" in str(exc_info.value)

    def test_roop_without_weights_dir(self, tmp_path):
        """Test that ROOP works without weights_dir."""
        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        source_image.write_text("mock")
        target_video.write_text("mock")

        config = SwapConfig(
            engine="roop",
            model_size=512,
            source_image=source_image,
            target_video=target_video,
            output_path=tmp_path / "output.mp4",
            weights_dir=None,  # ROOP doesn't need weights_dir
        )

        assert config.engine == "roop"
        assert config.weights_dir is None


class TestPipelineConfig:
    """Test PipelineConfig model."""

    def test_pipeline_config_creates_directories(self, tmp_path):
        """Test that PipelineConfig creates checkpoint and temp dirs."""
        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        weights_dir = tmp_path / "weights"
        source_image.write_text("mock")
        target_video.write_text("mock")
        weights_dir.mkdir()

        swap_config = SwapConfig(
            engine="simswap",
            model_size=512,
            source_image=source_image,
            target_video=target_video,
            output_path=tmp_path / "output.mp4",
            weights_dir=weights_dir,
        )

        checkpoint_dir = tmp_path / "checkpoints"
        temp_dir = tmp_path / "temp"

        pipeline_config = PipelineConfig(
            swap=swap_config,
            checkpoint_dir=checkpoint_dir,
            temp_dir=temp_dir,
        )

        # Directories should be created automatically
        assert checkpoint_dir.exists()
        assert temp_dir.exists()
        assert pipeline_config.enable_checkpoints is True
        assert pipeline_config.cleanup_temp is True


class TestEnvironmentConfig:
    """Test EnvironmentConfig loading from environment."""

    def test_from_env_with_defaults(self):
        """Test loading config with default values."""
        config = EnvironmentConfig.from_env()

        assert config.default_engine in ["roop", "simswap"]
        assert config.simswap_model_size in [128, 256, 512, 1024]
        assert isinstance(config.simswap_dir, Path)
        assert isinstance(config.roop_dir, Path)

    def test_from_env_with_custom_values(self, monkeypatch):
        """Test loading config with custom environment variables."""
        monkeypatch.setenv("DEFAULT_ENGINE", "roop")
        monkeypatch.setenv("SIMSWAP_MODEL_SIZE", "1024")
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")

        config = EnvironmentConfig.from_env()

        assert config.default_engine == "roop"
        assert config.simswap_model_size == 1024
        assert config.log_level == "DEBUG"

    def test_setup_cuda(self, monkeypatch):
        """Test CUDA environment setup."""
        config = EnvironmentConfig(cuda_visible_devices="1,2")

        config.setup_cuda()

        assert os.environ["CUDA_VISIBLE_DEVICES"] == "1,2"
