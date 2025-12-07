Awesome—here’s an expanded **`SETUP.md`** that includes not just install/run steps, but also **programming, coding, and architectural patterns** you (and an LLM assistant) can follow when extending or automating this project.

---

# 🧰 Family Face Swap Project — Setup & Engineering Guide

> 🎄 **Goal:** Recreate old family home videos by swapping kids’ faces with their grown-up faces using **ROOP (quick)** or **SimSwap (high-quality)**, then polish in **DaVinci Resolve**.

---

## 📦 Requirements

**Hardware**

* NVIDIA GPU (8–16 GB VRAM recommended)
* 16 GB+ RAM, SSD

**Software**

* Git, FFmpeg
* Miniconda/Mambaforge
* DaVinci Resolve (free is fine; Studio adds more AI tools)
* Windows / macOS / Linux (WSL works too)

---

## 🗂️ Repository Layout

```
family_face_swap/
├─ SETUP.md
├─ README.md
├─ setup.sh                 # macOS/Linux/WSL environment bootstrap
├─ setup.ps1                # Windows PowerShell bootstrap
├─ run_swap.py              # unified CLI runner (engine = roop | simswap)
├─ .env.example             # config template
├─ SimSwap/                 # cloned repo
├─ roop/                    # cloned repo
├─ scripts/                 # (optional) batch helpers, ffmpeg utilities
├─ configs/                 # YAML/TOML config variants per machine/workflow
└─ data/
   ├─ faces/                # adult face images (.jpg/.png)
   ├─ source_videos/        # childhood clips (.mp4)
   └─ outputs/              # generated results
```

---

## ⚙️ Step 1 — Install

### Windows (PowerShell, Run as Admin)

```powershell
.\setup.ps1
```

### macOS / Linux / WSL

```bash
bash setup.sh
```

**What this does**

* Creates **two conda envs**: `simswap-env` and `roop-env`
* Installs **PyTorch (CUDA if available)** and common deps
* Clones **SimSwap** and **ROOP**
* Creates `data/` folders

---

## 📥 Step 2 — Model Weights (SimSwap)

1. Visit SimSwap’s GitHub and download checkpoints (e.g., `arcface_model.pt`, `simswap_512.pt`).
2. Place them in:

   ```
   SimSwap/weights/
   ```
3. Copy `.env.example` → `.env` and confirm:

   ```
   SIMSWAP_WEIGHTS_DIR=SimSwap/weights
   ```

---

## 🧠 Step 3 — Choose Your Engine

| Mode            | Tool        | When to use                                         |
| --------------- | ----------- | --------------------------------------------------- |
| 🟢 Quick        | **ROOP**    | “One-image, one-click” preview; great for testing   |
| 🔵 High Quality | **SimSwap** | Better realism; scriptable; slower but controllable |

---

## 🚀 Step 4 — Run

### ROOP (Quick GUI)

```bash
conda activate roop-env
python roop/run.py
```

In the UI: load **target video**, load **source face** → Swap → Export.

### SimSwap (CLI, higher quality)

```bash
conda activate simswap-env
python run_swap.py \
  --engine simswap \
  --target data/source_videos/clip1.mp4 \
  --source data/faces/adult_face.jpg \
  --out data/outputs/clip1_simswap.mp4 \
  --simswap-size 512
```

> Tip: Work on **10–20s** clips first to validate quality, then process longer segments.

---

## 🎨 Step 5 — Polish in DaVinci Resolve

1. Import original + swapped clip.
2. Use **Fusion → Planar Tracker** or **Color → Surface Tracker** to tighten alignment.
3. Feather edges, match skin tone/exposure.
4. Add titles, transitions, and music.
5. Export H.264 1080p (or master to ProRes/DNx + make a web copy).

---

## 🧩 Troubleshooting (Quick)

* **CUDA not found** → update GPU drivers; install matching Torch CUDA wheels; ensure `nvidia-smi` works.
* **Missing weights** (SimSwap) → place checkpoints under `SimSwap/weights/`.
* **VRAM OOM** → downscale to 720/1080p, process shorter chunks, use 256-px models if offered; upscale later.
* **Flicker/Jitter** → try temporal smoothing (if supported), stabilize in Resolve, or run RIFE/Topaz frame interpolation post-process.

---

# 🧱 Engineering Patterns (for Coding & LLM Agents)

This section codifies **architectural + coding patterns** so an engineer (or an LLM assistant) can extend/automate the project safely and cleanly.

## 1) Architecture: **Ports & Adapters (Hexagonal)**

* **Domain**: “FaceSwapPipeline” (operations: load assets, swap, postprocess, export).
* **Ports (Interfaces)**: `FaceSwapEngine` (methods: `swap_video(source_image, target_video, out_path, **opts)`).
* **Adapters**: `RoopAdapter`, `SimSwapAdapter` wrap each engine’s CLI/SDK.
* **Orchestrator**: `PipelineRunner` composes steps and handles I/O, logging, retries, and checkpoints.
* **Config**: typed config via YAML + Pydantic.

**Benefits**: Engines can be swapped without touching the pipeline; easy to test with mocks.

---

## 2) Strategy + Factory Pattern

* **Strategy**: choose engine at runtime (`--engine roop|simswap`).
* **Factory**: `EngineFactory.create(engine_name, config)` returns the correct adapter.

```python
# patterns/engines.py
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, Optional, Dict, Any

class FaceSwapEngine(Protocol):
    def swap_video(self, source_image: Path, target_video: Path, out_path: Path, **opts: Any) -> None: ...

@dataclass
class RoopAdapter:
    roop_entry: Path
    python_bin: Path
    def swap_video(self, source_image, target_video, out_path, **opts):
        # Launch ROOP GUI or a headless wrapper if available
        # For GUI, raise NotImplementedError and instruct the user.
        raise NotImplementedError("ROOP runs via GUI. Use `python roop/run.py`.")

@dataclass
class SimSwapAdapter:
    script: Path
    cwd: Path
    python_bin: Path
    def swap_video(self, source_image, target_video, out_path, **opts):
        cmd = [
            str(self.python_bin), str(self.script),
            "--target_video", str(target_video),
            "--source_image", str(source_image),
            "--output_path", str(out_path),
        ]
        if "model_size" in opts:
            cmd += ["--model_size", str(opts["model_size"])]
        run_subprocess(cmd, cwd=self.cwd)

class EngineFactory:
    @staticmethod
    def create(name: str, ctx: Dict[str, Any]) -> FaceSwapEngine:
        if name == "simswap":
            return SimSwapAdapter(
                script=ctx["simswap_script"],
                cwd=ctx["simswap_dir"],
                python_bin=ctx["python_bin"],
            )
        elif name == "roop":
            return RoopAdapter(
                roop_entry=ctx["roop_entry"],
                python_bin=ctx["python_bin"],
            )
        raise ValueError(f"Unknown engine: {name}")
```

---

## 3) Pipeline Pattern + Idempotence

Define discrete, idempotent steps:

1. **Validate inputs** (existence, codecs)
2. **Prepare working dir** (temp frame cache)
3. **Run engine** (swap)
4. **Quality pass** (optional enhancers, denoise)
5. **Mux/export** (final container)
6. **Checksum + manifest** (reproducibility)

Each step writes a **checkpoint file** (e.g., `.done`), so re-runs skip finished stages.

---

## 4) Configuration & Contracts

* **Typed config** with Pydantic (validates paths/choices).
* Keep **machine-specific** overrides in `configs/` (e.g., `gpu_win.yaml`, `gpu_linux.yaml`).

```python
# patterns/config.py
from pydantic import BaseModel, Field, FilePath, DirectoryPath
from typing import Literal

class SwapConfig(BaseModel):
    engine: Literal["roop","simswap"] = "simswap"
    model_size: int = Field(512, ge=128, le=1024)
    source_image: FilePath
    target_video: FilePath
    output_path: FilePath
    weights_dir: DirectoryPath
```

---

## 5) Robust CLI UX

* Clear flags (`--engine`, `--source`, `--target`, `--out`).
* Verbose mode `-v/--verbose`, dry-run `--dry`.
* Exit codes: non-zero on failure.

```bash
python run_swap.py \
  --engine simswap \
  --target data/source_videos/a.mp4 \
  --source data/faces/b.jpg \
  --out data/outputs/a_b.mp4 \
  --simswap-size 512
```

---

## 6) Logging & Observability

* Use `logging` with rotating file handlers.
* Log **command invocations**, **durations**, **GPU info**, and **config snapshot**.
* Emit a **run manifest** (`outputs/run_YYYYMMDD_HHMM.json`) with inputs, git SHA, engine, and versions.

---

## 7) Testing Strategy

* **Unit tests**: mock subprocess calls; assert command lines and error handling.
* **Golden tests**: tiny 2-3 second videos checked for pipeline regressions (hash of first/last N frames).
* **Smoke tests**: CI job runs CLI with `--dry` to ensure wiring.

---

## 8) Performance Patterns

* Process long videos in **chunks** (e.g., 10–20s); concat after.
* **Downscale** to 1080p for swap; **upscale** post-process if needed.
* Use **FFmpeg stream copy** when possible to avoid re-encoding losses.

---

## 9) Error Handling & Recovery

* Wrap engine calls with **retry** (limited, with backoff) for transient issues.
* For deterministic failures (e.g., missing weights), **fail fast** with actionable messages.
* Always suggest **next action** in errors (e.g., “Place weights at … and rerun.”).

---

## 10) Security, Safety & Ethics

* **Consent** for all faces used.
* Keep outputs **private** (local disk, unlisted links).
* Avoid cloud uploads unless necessary.

---

## 11) Makefile/Taskfile (Developer Ergonomics)

**Makefile**

```makefile
.PHONY: roop simswap fmt test clean

ENV_SIM=simswap-env
ENV_ROOP=roop-env

roop:
	conda activate $(ENV_ROOP) && python roop/run.py

simswap:
	conda activate $(ENV_SIM) && \
	python run_swap.py --engine simswap --target $(T) --source $(S) --out $(O) --simswap-size 512

fmt:
	ruff check --fix . || true
	black .

test:
	pytest -q

clean:
	rm -rf data/outputs/* *.log tmp/
```

---

## 12) Example: LLM-Ready Docstrings & Contracts

When adding new functions, **pin behavior** with docstrings that include:

* **Purpose**, **inputs/outputs**, **side effects**
* **Preconditions** (e.g., “weights dir must exist”)
* **Failure modes** (raised exceptions)

```python
def validate_inputs(source_image: Path, target_video: Path, weights_dir: Path) -> None:
    """
    Validate project inputs.

    Preconditions:
      - 'source_image' exists and is a readable image file.
      - 'target_video' exists and is a readable video file.
      - 'weights_dir' exists and contains required SimSwap checkpoints when engine='simswap'.

    Raises:
      FileNotFoundError: if any required path is missing.
      ValueError: if extensions are unsupported.
    """
    ...
```

These contracts help both humans and LLMs generate safe, correct changes.

---

## 13) Sample Automation Script (Chunked Processing)

```bash
# scripts/batch_swap.sh
set -euo pipefail
ENGINE="${1:-simswap}"
SRC_DIR="data/source_videos"
FACE="data/faces/adult.jpg"
OUT_DIR="data/outputs"

for f in "$SRC_DIR"/*.mp4; do
  base="$(basename "$f" .mp4)"
  conda activate ${ENGINE}-env
  python run_swap.py \
    --engine "$ENGINE" \
    --target "$f" \
    --source "$FACE" \
    --out "$OUT_DIR/${base}_swap.mp4" \
    --simswap-size 512
done
```

---

## 14) Post-Process Recipes (FFmpeg)

* **Lossless concat** (same codec/params):

```bash
ffmpeg -f concat -safe 0 -i concat_list.txt -c copy data/outputs/final.mp4
```

* **Rewrap without re-encode**:

```bash
ffmpeg -i input.mp4 -c copy output.mp4
```

---

## 15) Roadmap Ideas

* Headless ROOP wrapper (if/when available) for CI-friendly quick swaps.
* Add **GFPGAN/CodeFormer** step post-swap for facial detail restoration.
* Optional **RIFE** frame interpolation for smoother motion.
* Web UI (FastAPI + NiceGUI/Gradio) to launch jobs from a browser.

---

## ✅ Quick Command Cheatsheet

| Task                  | Command                                                                                                                    |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| Install (Linux/macOS) | `bash setup.sh`                                                                                                            |
| Install (Windows)     | `.\setup.ps1`                                                                                                              |
| ROOP GUI              | `conda activate roop-env && python roop/run.py`                                                                            |
| SimSwap run           | `conda activate simswap-env && python run_swap.py --engine simswap --target ... --source ... --out ... --simswap-size 512` |
| Outputs               | `data/outputs/`                                                                                                            |

