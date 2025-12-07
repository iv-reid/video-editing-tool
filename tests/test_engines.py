"""
Unit tests for engines module.

Tests adapters, factory pattern, and engine interfaces.
"""

import sys
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import subprocess

from patterns.engines import (
    FaceSwapEngine,
    RoopAdapter,
    SimSwapAdapter,
    EngineFactory,
)


class TestRoopAdapter:
    """Test ROOP adapter."""

    def test_roop_adapter_creation(self, tmp_path):
        """Test creating a ROOP adapter."""
        adapter = RoopAdapter(
            roop_entry=tmp_path / "run.py",
            python_bin=Path(sys.executable),
        )

        assert adapter.roop_entry == tmp_path / "run.py"
        assert adapter.python_bin == Path(sys.executable)

    def test_roop_swap_video_raises_not_implemented(self, tmp_path):
        """Test that ROOP swap_video raises NotImplementedError (GUI required)."""
        adapter = RoopAdapter(
            roop_entry=tmp_path / "run.py",
            python_bin=Path(sys.executable),
        )

        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        out_path = tmp_path / "output.mp4"

        with pytest.raises(NotImplementedError) as exc_info:
            adapter.swap_video(source_image, target_video, out_path)

        assert "ROOP runs via GUI" in str(exc_info.value)
        assert "conda activate roop-env" in str(exc_info.value)


class TestSimSwapAdapter:
    """Test SimSwap adapter."""

    def test_simswap_adapter_creation(self, tmp_path):
        """Test creating a SimSwap adapter."""
        adapter = SimSwapAdapter(
            script=tmp_path / "test_video.py",
            cwd=tmp_path,
            python_bin=Path(sys.executable),
            weights_dir=tmp_path / "weights",
        )

        assert adapter.script == tmp_path / "test_video.py"
        assert adapter.cwd == tmp_path
        assert adapter.weights_dir == tmp_path / "weights"

    def test_simswap_validates_inputs(self, tmp_path):
        """Test that SimSwap validates input file existence."""
        script = tmp_path / "test_video.py"
        script.write_text("# mock script")

        adapter = SimSwapAdapter(
            script=script,
            cwd=tmp_path,
            python_bin=Path(sys.executable),
        )

        source_image = tmp_path / "nonexistent.jpg"
        target_video = tmp_path / "video.mp4"
        out_path = tmp_path / "output.mp4"

        with pytest.raises(FileNotFoundError) as exc_info:
            adapter.swap_video(source_image, target_video, out_path)

        assert "Source image not found" in str(exc_info.value)

    def test_simswap_validates_script_exists(self, tmp_path):
        """Test that SimSwap validates script existence."""
        adapter = SimSwapAdapter(
            script=tmp_path / "nonexistent.py",
            cwd=tmp_path,
            python_bin=Path(sys.executable),
        )

        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        out_path = tmp_path / "output.mp4"

        source_image.write_text("mock")
        target_video.write_text("mock")

        with pytest.raises(FileNotFoundError) as exc_info:
            adapter.swap_video(source_image, target_video, out_path)

        assert "SimSwap script not found" in str(exc_info.value)

    @patch("subprocess.run")
    def test_simswap_swap_video_success(self, mock_run, tmp_path):
        """Test successful SimSwap execution."""
        # Setup
        script = tmp_path / "test_video.py"
        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        out_path = tmp_path / "output.mp4"

        script.write_text("# mock script")
        source_image.write_text("mock image")
        target_video.write_text("mock video")

        # Mock successful subprocess
        mock_result = MagicMock()
        mock_result.stdout = "Success"
        mock_run.return_value = mock_result

        adapter = SimSwapAdapter(
            script=script,
            cwd=tmp_path,
            python_bin=Path(sys.executable),
        )

        # Execute
        adapter.swap_video(
            source_image=source_image,
            target_video=target_video,
            out_path=out_path,
            model_size=512,
            use_mask=True,
        )

        # Verify subprocess was called correctly
        mock_run.assert_called_once()
        call_args = mock_run.call_args

        # Check command contains expected arguments
        cmd = call_args[0][0]
        assert str(script) in cmd
        assert "--target_video" in cmd
        assert str(target_video) in cmd
        assert "--source_image" in cmd
        assert str(source_image) in cmd
        assert "--output_path" in cmd
        assert str(out_path) in cmd
        assert "--model_size" in cmd
        assert "512" in cmd

        # Check kwargs
        assert call_args[1]["cwd"] == tmp_path
        assert call_args[1]["check"] is True

    @patch("subprocess.run")
    def test_simswap_swap_video_failure(self, mock_run, tmp_path):
        """Test SimSwap execution failure."""
        # Setup
        script = tmp_path / "test_video.py"
        source_image = tmp_path / "face.jpg"
        target_video = tmp_path / "video.mp4"
        out_path = tmp_path / "output.mp4"

        script.write_text("# mock script")
        source_image.write_text("mock image")
        target_video.write_text("mock video")

        # Mock failed subprocess
        mock_run.side_effect = subprocess.CalledProcessError(
            returncode=1,
            cmd=["python", "test.py"],
            stderr="Error: CUDA out of memory"
        )

        adapter = SimSwapAdapter(
            script=script,
            cwd=tmp_path,
            python_bin=Path(sys.executable),
        )

        # Execute and expect failure
        with pytest.raises(subprocess.CalledProcessError):
            adapter.swap_video(
                source_image=source_image,
                target_video=target_video,
                out_path=out_path,
            )


class TestEngineFactory:
    """Test engine factory pattern."""

    def test_create_simswap_adapter(self, tmp_path):
        """Test factory creates SimSwap adapter."""
        context = {
            "simswap_script": tmp_path / "test_video.py",
            "simswap_dir": tmp_path,
            "python_bin": Path(sys.executable),
            "weights_dir": tmp_path / "weights",
        }

        engine = EngineFactory.create("simswap", context)

        assert isinstance(engine, SimSwapAdapter)
        assert engine.script == context["simswap_script"]
        assert engine.cwd == context["simswap_dir"]

    def test_create_roop_adapter(self, tmp_path):
        """Test factory creates ROOP adapter."""
        context = {
            "roop_entry": tmp_path / "run.py",
            "python_bin": Path(sys.executable),
        }

        engine = EngineFactory.create("roop", context)

        assert isinstance(engine, RoopAdapter)
        assert engine.roop_entry == context["roop_entry"]
        assert engine.python_bin == context["python_bin"]

    def test_create_unknown_engine_raises_error(self, tmp_path):
        """Test factory raises ValueError for unknown engine."""
        context = {}

        with pytest.raises(ValueError) as exc_info:
            EngineFactory.create("unknown_engine", context)

        assert "Unknown engine: unknown_engine" in str(exc_info.value)
        assert "Supported engines: 'roop', 'simswap'" in str(exc_info.value)

    def test_create_missing_context_raises_error(self, tmp_path):
        """Test factory raises KeyError for missing context."""
        context = {}  # Missing required keys

        with pytest.raises(KeyError):
            EngineFactory.create("simswap", context)


class TestFaceSwapEngineProtocol:
    """Test FaceSwapEngine protocol compliance."""

    def test_simswap_implements_protocol(self, tmp_path):
        """Test that SimSwapAdapter implements FaceSwapEngine protocol."""
        adapter = SimSwapAdapter(
            script=tmp_path / "test.py",
            cwd=tmp_path,
            python_bin=Path(sys.executable),
        )

        # Check protocol method exists
        assert hasattr(adapter, "swap_video")
        assert callable(adapter.swap_video)

    def test_roop_implements_protocol(self, tmp_path):
        """Test that RoopAdapter implements FaceSwapEngine protocol."""
        adapter = RoopAdapter(
            roop_entry=tmp_path / "run.py",
            python_bin=Path(sys.executable),
        )

        # Check protocol method exists
        assert hasattr(adapter, "swap_video")
        assert callable(adapter.swap_video)
