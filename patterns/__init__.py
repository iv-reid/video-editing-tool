"""
Patterns module for the Family Face Swap project.

This module implements architectural patterns for clean, maintainable code:
- Ports & Adapters (Hexagonal Architecture)
- Factory Pattern
- Strategy Pattern
"""

from .engines import FaceSwapEngine, RoopAdapter, SimSwapAdapter, EngineFactory
from .config import SwapConfig, PipelineConfig
from .pipeline import PipelineRunner, PipelineStep

__all__ = [
    "FaceSwapEngine",
    "RoopAdapter",
    "SimSwapAdapter",
    "EngineFactory",
    "SwapConfig",
    "PipelineConfig",
    "PipelineRunner",
    "PipelineStep",
]
