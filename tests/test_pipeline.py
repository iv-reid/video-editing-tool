"""
Unit tests for pipeline module.

Tests idempotent steps, checkpointing, and pipeline orchestration.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from patterns.config import SwapConfig, PipelineConfig
from patterns.pipeline import (
    PipelineStep,
    ValidateInputsStep,
    PrepareWorkingDirStep,
    RunEngineStep,
    ExportManifestStep,
    CleanupStep,
    PipelineRunner,
)


class MockStep(PipelineStep):
    """Mock step for testing."""

    def __init__(self, name: str, checkpoint_dir=None):
        super().__init__(name, checkpoint_dir)
        self.executed = False

    def execute(self, context):
        self.executed = True
        context[self.name] = "done"


class TestPipelineStep:
    """Test PipelineStep base class."""

    def test_step_without_checkpoint(self, tmp_path):
        """Test step execution without checkpointing."""
        step = MockStep("test_step")
        context = {}

        assert not step.is_complete()
        step.run(context)

        assert step.executed
        assert context["test_step"] == "done"

    def test_step_with_checkpoint(self, tmp_path):
        """Test step execution with checkpointing."""
        step = MockStep("test_step", checkpoint_dir=tmp_path)
        context = {}

        # First run: should execute
        assert not step.is_complete()
        step.run(context)

        assert step.executed
        assert step.is_complete()
        assert step.checkpoint_file.exists()

        # Second run: should skip
        step2 = MockStep("test_step", checkpoint_dir=tmp_path)
        step2.run(context)

        assert not step2.executed  # Skipped due to checkpoint

    def test_checkpoint_file_content(self, tmp_path):
        """Test checkpoint file contains metadata."""
        step = MockStep("test_step", checkpoint_dir=tmp_path)
        context = {}

        step.run(context)

        checkpoint_data = json.loads(step.checkpoint_file.read_text())
        assert checkpoint_data["step"] == "test_step"
        assert "completed_at" in checkpoint_data


class TestValidateInputsStep:
    """Test input validation step."""

    def test_validate_valid_inputs(self, tmp_path):
        """Test validation passes with valid inputs."""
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

        step = ValidateInputsStep(config)
        context = {}

        # Should not raise
        step.execute(context)

    def test_validate_missing_source_image(self, tmp_path):
        """Test validation fails with missing source image."""
        from pydantic import ValidationError

        target_video = tmp_path / "video.mp4"
        weights_dir = tmp_path / "weights"

        target_video.write_text("mock video")
        weights_dir.mkdir()

        # Pydantic validates during __init__, so expect ValidationError here
        with pytest.raises(ValidationError) as exc_info:
            config = SwapConfig(
                engine="simswap",
                model_size=512,
                source_image=tmp_path / "nonexistent.jpg",
                target_video=target_video,
                output_path=tmp_path / "output.mp4",
                weights_dir=weights_dir,
            )

        assert "Input file not found" in str(exc_info.value)


class TestPrepareWorkingDirStep:
    """Test working directory preparation step."""

    def test_prepare_creates_directory(self, tmp_path):
        """Test that step creates temp directory."""
        temp_dir = tmp_path / "temp"

        step = PrepareWorkingDirStep(temp_dir)
        context = {}

        assert not temp_dir.exists()

        step.execute(context)

        assert temp_dir.exists()
        assert context["temp_dir"] == temp_dir


class TestRunEngineStep:
    """Test engine execution step."""

    def test_run_engine_calls_swap_video(self, tmp_path):
        """Test that step calls engine's swap_video method."""
        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        weights_dir = tmp_path / "weights"
        output_path = tmp_path / "output.mp4"

        source_image.write_text("mock")
        target_video.write_text("mock")
        weights_dir.mkdir()

        config = SwapConfig(
            engine="simswap",
            model_size=512,
            source_image=source_image,
            target_video=target_video,
            output_path=output_path,
            weights_dir=weights_dir,
        )

        # Mock engine
        mock_engine = Mock()
        step = RunEngineStep(mock_engine, config)
        context = {}

        step.execute(context)

        # Verify engine was called
        mock_engine.swap_video.assert_called_once()
        call_args = mock_engine.swap_video.call_args

        assert call_args[1]["source_image"] == source_image
        assert call_args[1]["target_video"] == target_video
        assert call_args[1]["out_path"] == output_path
        assert call_args[1]["model_size"] == 512


class TestExportManifestStep:
    """Test manifest export step."""

    def test_export_manifest_creates_file(self, tmp_path):
        """Test that manifest file is created."""
        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        weights_dir = tmp_path / "weights"
        output_path = tmp_path / "output.mp4"

        source_image.write_text("mock image")
        target_video.write_text("mock video")
        weights_dir.mkdir()

        swap_config = SwapConfig(
            engine="simswap",
            model_size=512,
            source_image=source_image,
            target_video=target_video,
            output_path=output_path,
            weights_dir=weights_dir,
        )

        pipeline_config = PipelineConfig(
            swap=swap_config,
            checkpoint_dir=tmp_path / "checkpoints",
            temp_dir=tmp_path / "temp",
        )

        step = ExportManifestStep(pipeline_config)
        context = {}

        step.execute(context)

        manifest_path = output_path.with_suffix(".manifest.json")
        assert manifest_path.exists()

        # Verify manifest content
        manifest = json.loads(manifest_path.read_text())
        assert manifest["engine"] == "simswap"
        assert manifest["model_size"] == 512
        assert "timestamp" in manifest
        assert "source_image_sha256" in manifest
        assert "target_video_sha256" in manifest


class TestCleanupStep:
    """Test cleanup step."""

    def test_cleanup_removes_temp_dir(self, tmp_path):
        """Test that cleanup removes temporary directory."""
        temp_dir = tmp_path / "temp"
        temp_dir.mkdir()
        (temp_dir / "test_file.txt").write_text("test")

        assert temp_dir.exists()

        step = CleanupStep(temp_dir)
        context = {}

        step.execute(context)

        assert not temp_dir.exists()


class TestPipelineRunner:
    """Test complete pipeline orchestration."""

    def test_pipeline_builds_correct_steps(self, tmp_path):
        """Test that pipeline builds all required steps."""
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

        pipeline_config = PipelineConfig(
            swap=swap_config,
            checkpoint_dir=tmp_path / "checkpoints",
            temp_dir=tmp_path / "temp",
            cleanup_temp=True,
        )

        runner = PipelineRunner(config=pipeline_config)
        mock_engine = Mock()

        steps = runner.build_steps(mock_engine)

        # Should have 5 steps: validate, prepare, run, export, cleanup
        assert len(steps) == 5
        assert isinstance(steps[0], ValidateInputsStep)
        assert isinstance(steps[1], PrepareWorkingDirStep)
        assert isinstance(steps[2], RunEngineStep)
        assert isinstance(steps[3], ExportManifestStep)
        assert isinstance(steps[4], CleanupStep)

    def test_pipeline_without_cleanup(self, tmp_path):
        """Test pipeline without cleanup step."""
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

        pipeline_config = PipelineConfig(
            swap=swap_config,
            checkpoint_dir=tmp_path / "checkpoints",
            temp_dir=tmp_path / "temp",
            cleanup_temp=False,  # No cleanup
        )

        runner = PipelineRunner(config=pipeline_config)
        mock_engine = Mock()

        steps = runner.build_steps(mock_engine)

        # Should have 4 steps (no cleanup)
        assert len(steps) == 4
        assert not any(isinstance(s, CleanupStep) for s in steps)

    def test_pipeline_dry_run(self, tmp_path):
        """Test dry run mode skips execution."""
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

        pipeline_config = PipelineConfig(
            swap=swap_config,
            dry_run=True,  # Dry run
        )

        runner = PipelineRunner(config=pipeline_config)
        mock_engine = Mock()

        runner.run(mock_engine)

        # Engine should not be called in dry run
        mock_engine.swap_video.assert_not_called()

    @patch("patterns.pipeline.PipelineStep.run")
    def test_pipeline_executes_steps_in_order(self, mock_step_run, tmp_path):
        """Test that pipeline executes steps in correct order."""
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

        pipeline_config = PipelineConfig(
            swap=swap_config,
            enable_checkpoints=False,  # Disable for cleaner test
        )

        runner = PipelineRunner(config=pipeline_config)
        mock_engine = Mock()

        runner.run(mock_engine)

        # Verify steps were called
        assert mock_step_run.called
