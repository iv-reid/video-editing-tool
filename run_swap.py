#!/usr/bin/env python3
"""
Family Face Swap CLI - Unified runner for ROOP and SimSwap engines.

Usage:
    python run_swap.py --engine simswap --target video.mp4 --source face.jpg --out result.mp4

For detailed options:
    python run_swap.py --help
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

from patterns.config import (
    SwapConfig, PipelineConfig, EnvironmentConfig,
    IdentifyConfig, SelectiveSwapConfig
)
from patterns.engines import EngineFactory
from patterns.pipeline import PipelineRunner, IdentifyPipelineRunner


def setup_logging(log_level: str, log_file: Optional[Path] = None) -> None:
    """
    Configure logging for the application.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional file path for logging
    """
    handlers = [logging.StreamHandler(sys.stdout)]

    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_file))

    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Family Face Swap - Multi-face identification and swapping",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Single face swap (traditional mode)
  python run_swap.py \\
    --mode single \\
    --engine simswap \\
    --target data/source_videos/childhood.mp4 \\
    --source data/faces/adult.jpg \\
    --out data/outputs/result.mp4

  # Identify faces in video (generates preview + JSON)
  python run_swap.py \\
    --mode identify \\
    --target data/source_videos/childhood.mp4 \\
    --out data/outputs/

  # Selective multi-face swap with JSON config
  python run_swap.py \\
    --mode selective \\
    --target data/source_videos/childhood.mp4 \\
    --swap-config data/outputs/childhood_faces.json \\
    --out data/outputs/result.mp4

  # Selective swap with single source for all selected faces
  python run_swap.py \\
    --mode selective \\
    --target data/source_videos/childhood.mp4 \\
    --swap-config data/outputs/childhood_faces.json \\
    --source data/faces/adult.jpg \\
    --out data/outputs/result.mp4

Environment:
  Configuration can be loaded from .env file. See .env.example for details.
        """
    )

    # Mode selection
    parser.add_argument(
        "--mode",
        type=str,
        choices=["single", "identify", "selective"],
        default="single",
        help="Operation mode: single (traditional), identify (scan faces), selective (multi-face swap)",
    )

    # Common arguments
    parser.add_argument(
        "--target",
        type=Path,
        required=True,
        help="Target video file",
    )
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Output path (video file for single/selective, directory for identify)",
    )

    # Single mode arguments
    parser.add_argument(
        "--engine",
        type=str,
        choices=["roop", "simswap"],
        help="Face swap engine (for single mode)",
    )
    parser.add_argument(
        "--source",
        type=Path,
        help="Source face image (for single mode, or single-source selective mode)",
    )

    # Selective mode arguments
    parser.add_argument(
        "--swap-config",
        type=Path,
        help="Face manifest JSON config (for selective mode)",
    )

    # Identify mode arguments
    parser.add_argument(
        "--det-threshold",
        type=float,
        default=0.6,
        help="Face detection confidence threshold (identify mode)",
    )
    parser.add_argument(
        "--cluster-threshold",
        type=float,
        default=0.4,
        help="Face clustering similarity threshold (identify mode)",
    )
    parser.add_argument(
        "--min-frames",
        type=int,
        default=5,
        help="Minimum frames for an identity (identify mode)",
    )
    parser.add_argument(
        "--sample-rate",
        type=int,
        default=5,
        help="Process every Nth frame (identify mode)",
    )
    parser.add_argument(
        "--max-frames",
        type=int,
        help="Maximum frames to process (identify mode)",
    )

    # Optional engine settings
    parser.add_argument(
        "--simswap-size",
        type=int,
        choices=[224, 256, 512, 1024],
        help="SimSwap crop size (default: 224 - use 224 for standard model)",
    )
    parser.add_argument(
        "--use-mask",
        action="store_true",
        help="Enable face masking for better blending",
    )
    parser.add_argument(
        "--crop-size",
        type=int,
        help="Face crop size for processing",
    )
    parser.add_argument(
        "--id-thres",
        type=float,
        help="ID threshold for face matching (lower=stricter, default=0.12)",
    )

    # Optional paths
    parser.add_argument(
        "--weights-dir",
        type=Path,
        help="Directory containing model weights (default: from .env)",
    )
    parser.add_argument(
        "--simswap-dir",
        type=Path,
        help="SimSwap repository directory (default: from .env)",
    )
    parser.add_argument(
        "--roop-dir",
        type=Path,
        help="ROOP repository directory (default: from .env)",
    )

    # Pipeline options
    parser.add_argument(
        "--no-checkpoints",
        action="store_true",
        help="Disable checkpointing (run all steps every time)",
    )
    parser.add_argument(
        "--no-cleanup",
        action="store_true",
        help="Keep temporary files after completion",
    )
    parser.add_argument(
        "--dry",
        action="store_true",
        help="Dry run: validate configuration without executing",
    )

    # Logging
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging (DEBUG level)",
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        help="Write logs to file (in addition to console)",
    )

    return parser.parse_args()


def main() -> int:
    """
    Main entrypoint for the CLI.

    Returns:
        Exit code (0 = success, non-zero = failure)
    """
    args = parse_args()

    # Load environment configuration
    env_config = EnvironmentConfig.from_env()

    # Setup logging
    log_level = "DEBUG" if args.verbose else env_config.log_level
    log_file = args.log_file
    if not log_file and not args.dry:
        # Auto-generate log file if not in dry-run mode
        env_config.log_dir.mkdir(parents=True, exist_ok=True)
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = env_config.log_dir / f"run_{timestamp}.log"

    setup_logging(log_level, log_file)
    logger = logging.getLogger(__name__)

    # Apply CUDA settings
    env_config.setup_cuda()

    # Route to appropriate mode handler
    if args.mode == "identify":
        return run_identify_mode(args, env_config, logger)
    elif args.mode == "selective":
        return run_selective_mode(args, env_config, logger)
    else:  # single mode
        return run_single_mode(args, env_config, logger)


def run_identify_mode(args, env_config, logger) -> int:
    """Run face identification mode."""
    try:
        # Build identify configuration
        identify_config = IdentifyConfig(
            target_video=args.target,
            output_dir=args.out,
            det_threshold=args.det_threshold,
            cluster_threshold=args.cluster_threshold,
            min_frames=args.min_frames,
            sample_rate=args.sample_rate,
            max_frames=args.max_frames
        )

        logger.info(f"Starting face identification pipeline")
        logger.info(f"Target: {identify_config.target_video}")
        logger.info(f"Output: {identify_config.output_dir}")
        logger.info(f"Sample rate: every {identify_config.sample_rate}th frame")

        # Run identify pipeline
        runner = IdentifyPipelineRunner(config=identify_config)
        runner.run(enable_checkpoints=not args.no_checkpoints)

        return 0

    except Exception as e:
        logger.error(f"Identify pipeline failed: {e}", exc_info=args.verbose)
        return 1


def run_selective_mode(args, env_config, logger) -> int:
    """Run selective multi-face swap mode."""
    try:
        # Validate required arguments
        if not args.swap_config:
            logger.error("--swap-config is required for selective mode")
            return 1

        # Build selective swap configuration
        selective_config = SelectiveSwapConfig.from_manifest(
            manifest_path=args.swap_config,
            target_video=args.target,
            output_path=args.out,
            single_source=args.source,  # Optional
            weights_dir=args.weights_dir or env_config.simswap_weights_dir,
            model_size=args.simswap_size,  # Optional
            use_mask=args.use_mask if args.use_mask else None,  # Optional
            id_thres=args.id_thres  # Optional
        )

        logger.info(f"Starting selective face swap pipeline")
        logger.info(f"Target: {selective_config.target_video}")
        logger.info(f"Manifest: {selective_config.manifest_path}")
        logger.info(f"Output: {selective_config.output_path}")
        logger.info(f"Mode: {selective_config.mode}")

        # Create engine (always SimSwap for selective mode)
        simswap_dir = args.simswap_dir or env_config.simswap_dir
        engine_context = {
            "simswap_script": Path("test_video_swapsingle.py"),
            "simswap_dir": simswap_dir,
            "python_bin": Path(sys.executable),
            "weights_dir": selective_config.weights_dir,
        }
        engine = EngineFactory.create("simswap", engine_context)

        # Run selective swap via pipeline
        from patterns.pipeline import SelectiveSwapStep
        checkpoint_dir = env_config.temp_dir / "checkpoints" if not args.no_checkpoints else None

        step = SelectiveSwapStep(
            config=selective_config,
            engine=engine,
            checkpoint_dir=checkpoint_dir
        )

        context = {}
        step.run(context)

        logger.info(f"SUCCESS: Output saved to {selective_config.output_path}")
        return 0

    except Exception as e:
        logger.error(f"Selective swap failed: {e}", exc_info=args.verbose)
        return 1


def run_single_mode(args, env_config, logger) -> int:
    """Run traditional single-face swap mode."""
    try:
        # Validate required arguments
        if not args.source:
            logger.error("--source is required for single mode")
            return 1

        # Determine engine
        engine_name = args.engine or env_config.default_engine

        # Build swap configuration
        swap_config = SwapConfig(
            engine=engine_name,
            model_size=args.simswap_size or env_config.simswap_model_size,
            source_image=args.source,
            target_video=args.target,
            output_path=args.out,
            weights_dir=args.weights_dir or env_config.simswap_weights_dir,
            use_mask=args.use_mask,
            crop_size=args.crop_size,
        )

        # Build pipeline configuration
        pipeline_config = PipelineConfig(
            swap=swap_config,
            enable_checkpoints=not args.no_checkpoints,
            checkpoint_dir=env_config.temp_dir / "checkpoints",
            log_level=logger.level,
            log_file=args.log_file,
            temp_dir=env_config.temp_dir,
            cleanup_temp=not args.no_cleanup,
            dry_run=args.dry,
        )

        # Create engine adapter
        simswap_dir = args.simswap_dir or env_config.simswap_dir
        roop_dir = args.roop_dir or env_config.roop_dir

        engine_context = {
            "simswap_script": Path("test_video_swapsingle.py"),
            "simswap_dir": simswap_dir,
            "roop_entry": roop_dir / "run.py",
            "python_bin": Path(sys.executable),
            "weights_dir": swap_config.weights_dir,
        }

        engine = EngineFactory.create(engine_name, engine_context)

        # Run pipeline
        logger.info(f"Starting face swap pipeline (engine={engine_name})")
        logger.info(f"Source: {swap_config.source_image}")
        logger.info(f"Target: {swap_config.target_video}")
        logger.info(f"Output: {swap_config.output_path}")

        runner = PipelineRunner(config=pipeline_config)
        runner.run(engine)

        if not args.dry:
            logger.info(f"SUCCESS: Output saved to {swap_config.output_path}")
        return 0

    except NotImplementedError as e:
        # ROOP GUI instruction
        logger.info(str(e))
        return 0

    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=args.verbose)
        return 1


if __name__ == "__main__":
    sys.exit(main())
