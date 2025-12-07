# Project Reorganization Plan

**Date**: 2025-10-25
**Branch**: quality-improvements
**Purpose**: Improve project structure, clarity, and maintainability

---

## Current Structure Analysis

### Current Top-Level Layout
```
editing/
├── .claude/              # Claude Code settings
├── configs/              # Machine-specific configs
├── data/                 # Input/output data
├── docs/                 # Documentation (4 major docs)
├── logs/                 # Runtime logs
├── patterns/             # Core domain logic (5 modules)
├── roop/                 # ROOP engine (external)
├── scripts/              # Batch processing
├── SimSwap/              # SimSwap engine (external)
├── test_output/          # Test artifacts
├── tests/                # Unit tests (4 test files)
├── tmp/                  # Temporary files
├── tools/                # Utility scripts (10 tools)
├── run_swap.py           # Main CLI entry point
├── .env                  # Environment config
├── .gitignore
├── Makefile
├── pyproject.toml
├── README.md
└── requirements.txt
```

### Issues Identified

1. **Scattered Configuration**
   - `.env` at root
   - `configs/` directory
   - Settings mixed with code

2. **Unclear Separation**
   - `patterns/` (domain logic)
   - `tools/` (utilities)
   - `scripts/` (batch processing)
   - Lines are blurry

3. **Documentation Sprawl**
   - 4 major docs in `docs/`
   - README also has extensive content
   - No clear hierarchy

4. **Test Artifacts**
   - `test_output/` mixed with `tmp/`
   - Not in gitignore structure

5. **External Dependencies**
   - `roop/` and `SimSwap/` at root
   - Should be clearer they're external

---

## Proposed Reorganization

### Goals
1. **Clear separation** of concerns
2. **Intuitive navigation** for new users
3. **Maintainable structure** as project grows
4. **Better documentation hierarchy**
5. **Cleaner development workflow**

### New Structure

```
editing/
├── .github/                    # GitHub-specific files
│   └── workflows/              # CI/CD (future)
│
├── docs/                       # Documentation hub
│   ├── README.md               # Docs index
│   ├── guides/                 # User guides
│   │   ├── QUICKSTART.md      # Get started fast
│   │   ├── MULTI_FACE_GUIDE.md
│   │   └── QUALITY_PRESETS.md
│   ├── architecture/           # Technical docs
│   │   ├── DESIGN.md           # Architecture overview
│   │   ├── QUALITY_AUDIT.md
│   │   └── API_REFERENCE.md
│   ├── setup/                  # Installation docs
│   │   ├── INSTALLATION.md
│   │   ├── MODELS.md           # Model download guide
│   │   └── TROUBLESHOOTING.md
│   └── development/            # Dev docs
│       ├── CONTRIBUTING.md
│       ├── TESTING.md
│       └── CHANGELOG.md
│
├── src/                        # Source code (rename from patterns/)
│   ├── __init__.py
│   ├── cli/                    # CLI layer
│   │   ├── __init__.py
│   │   ├── main.py             # Main entry point (run_swap.py)
│   │   └── args.py             # Argument parsing
│   ├── core/                   # Domain logic
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── pipeline.py
│   │   └── models.py
│   ├── adapters/               # Engine adapters
│   │   ├── __init__.py
│   │   ├── engines.py
│   │   └── face_tracker.py
│   ├── services/               # Application services
│   │   ├── __init__.py
│   │   └── preview_generator.py
│   └── utils/                  # Shared utilities
│       ├── __init__.py
│       └── logging.py
│
├── tools/                      # Developer utilities
│   ├── setup/                  # Setup helpers
│   │   ├── download_antelope.py
│   │   ├── download_simswap_weights.py
│   │   └── verify_installation.py
│   ├── dev/                    # Development tools
│   │   ├── debug_face_detection.py
│   │   ├── test_detection_simple.py
│   │   └── test_different_thresholds.py
│   └── utilities/              # Runtime utilities
│       ├── review_faces.py
│       └── extract_frames.py
│
├── tests/                      # Test suite
│   ├── __init__.py
│   ├── unit/                   # Unit tests
│   │   ├── test_config.py
│   │   ├── test_engines.py
│   │   └── test_pipeline.py
│   ├── integration/            # Integration tests
│   │   └── test_full_pipeline.py
│   ├── fixtures/               # Test data
│   │   └── generate_test_data.py
│   └── conftest.py             # Pytest config
│
├── config/                     # Configuration (rename from configs/)
│   ├── .env.example            # Template
│   ├── presets/                # Quality presets
│   │   ├── best_quality.yaml
│   │   ├── balanced.yaml
│   │   └── fast_preview.yaml
│   └── machines/               # Machine-specific
│       └── gpu_example.yaml
│
├── external/                   # External dependencies
│   ├── README.md               # Setup instructions
│   ├── SimSwap/                # Submodule or install dir
│   └── roop/                   # Submodule or install dir
│
├── data/                       # User data (gitignored)
│   ├── README.md               # Data structure guide
│   ├── faces/                  # Source faces
│   ├── videos/                 # Source videos
│   └── outputs/                # Results
│
├── .artifacts/                 # Build/runtime artifacts (gitignored)
│   ├── logs/                   # Runtime logs
│   ├── tmp/                    # Temporary files
│   └── cache/                  # Model cache
│
├── scripts/                    # Automation scripts
│   ├── batch_swap.sh
│   ├── setup.sh
│   └── setup.ps1
│
├── .env                        # Environment config (gitignored)
├── .gitignore
├── LICENSE
├── Makefile
├── pyproject.toml
├── README.md                   # Main readme
└── requirements.txt
```

---

## Migration Strategy

### Phase 1: Documentation Reorganization
**Impact**: Low
**Effort**: 1-2 hours
**Benefits**: Immediate clarity improvement

**Actions**:
1. Create `docs/guides/`, `docs/architecture/`, `docs/setup/`, `docs/development/`
2. Move existing docs:
   - `MULTI_FACE_GUIDE.md` → `docs/guides/`
   - `QUALITY_PRESETS.md` → `docs/guides/`
   - `QUALITY_IMPROVEMENT_AUDIT.md` → `docs/architecture/`
   - `512_MODEL_IMPLEMENTATION.md` → `docs/setup/MODELS.md`
   - `setup.md` → `docs/setup/INSTALLATION.md`
3. Create `docs/README.md` as documentation index
4. Update cross-references

**Backward Compatibility**: Create symlinks at old locations

---

### Phase 2: Source Code Restructuring
**Impact**: Medium
**Effort**: 3-4 hours
**Benefits**: Better code organization, clearer architecture

**Actions**:
1. Rename `patterns/` → `src/`
2. Create subdirectories:
   - `src/cli/` - Move CLI logic from `run_swap.py`
   - `src/core/` - Core domain logic
   - `src/adapters/` - Engine adapters
   - `src/services/` - Application services
3. Update all imports
4. Update tests
5. Create `src/__init__.py` with public API

**Backward Compatibility**:
- Keep `run_swap.py` as thin wrapper
- Import from new locations

---

### Phase 3: Tools & Utilities Organization
**Impact**: Low
**Effort**: 1 hour
**Benefits**: Easier to find and use tools

**Actions**:
1. Create subdirectories in `tools/`:
   - `tools/setup/` - Installation helpers
   - `tools/dev/` - Development/debugging
   - `tools/utilities/` - Runtime utilities
2. Move tools to appropriate subdirectories
3. Add `tools/README.md` with tool descriptions

---

### Phase 4: Configuration Consolidation
**Impact**: Low
**Effort**: 1 hour
**Benefits**: Single source of configuration

**Actions**:
1. Rename `configs/` → `config/`
2. Create `config/presets/` for quality presets
3. Create `.env.example` template
4. Move machine configs to `config/machines/`
5. Update documentation

---

### Phase 5: External Dependencies Isolation
**Impact**: Medium (requires testing)
**Effort**: 2 hours
**Benefits**: Clearer dependency management

**Actions**:
1. Create `external/` directory
2. Move `SimSwap/` → `external/SimSwap/`
3. Move `roop/` → `external/roop/`
4. Update all path references
5. Create `external/README.md` with setup instructions
6. Update `.gitignore` to exclude external binaries

---

### Phase 6: Artifacts & Outputs
**Impact**: Low
**Effort**: 30 minutes
**Benefits**: Cleaner root directory

**Actions**:
1. Create `.artifacts/` for runtime files
2. Move `logs/` → `.artifacts/logs/`
3. Move `tmp/` → `.artifacts/tmp/`
4. Remove `test_output/` (add to `.artifacts/tests/`)
5. Update paths in code
6. Update `.gitignore`

---

## Benefits of Reorganization

### 1. Clarity
- **Documentation**: Clear hierarchy (guides vs architecture vs setup)
- **Code**: Obvious where to find things (`src/core/` vs `src/adapters/`)
- **Tools**: Organized by purpose (setup vs dev vs utilities)

### 2. Maintainability
- **Scalability**: Room to grow without clutter
- **Modularity**: Clear boundaries between components
- **Testing**: Test organization mirrors code organization

### 3. Onboarding
- **New Users**: Start with `docs/guides/QUICKSTART.md`
- **New Developers**: Clear code structure in `src/`
- **Contributors**: `docs/development/CONTRIBUTING.md`

### 4. Professional
- **Standard Structure**: Follows Python project conventions
- **Clean Root**: Only essential files at top level
- **Documentation First**: Prominent docs directory

---

## Implementation Approach

### Option A: Big Bang (Not Recommended)
- Do all phases at once
- **Risk**: High chance of breakage
- **Benefit**: Done faster
- **Downside**: Hard to test incrementally

### Option B: Incremental (Recommended)
- Do one phase at a time
- Test after each phase
- **Risk**: Low
- **Benefit**: Each phase adds value
- **Downside**: Takes longer total time

### Option C: Parallel Branch
- Create `reorganization` branch
- Implement all phases
- Test thoroughly
- Merge when complete
- **Risk**: Medium
- **Benefit**: Production unaffected during work
- **Downside**: May have merge conflicts

---

## Recommended Approach

**Start with Phase 1 (Documentation)** on current branch:
1. Low risk
2. Immediate value
3. No code changes
4. Easy to test

**Then evaluate** if remaining phases are worth it based on:
- Team size
- Project maturity
- Breaking change tolerance
- Available time

---

## Quick Wins (Can Do Now)

### 1. Documentation Index
Create `docs/README.md`:
```markdown
# Documentation

## Getting Started
- [Quick Start Guide](guides/QUICKSTART.md)
- [Installation](setup/INSTALLATION.md)
- [Model Setup](setup/MODELS.md)

## User Guides
- [Multi-Face Workflow](guides/MULTI_FACE_GUIDE.md)
- [Quality Presets](guides/QUALITY_PRESETS.md)

## Technical
- [Architecture](architecture/DESIGN.md)
- [Quality Analysis](architecture/QUALITY_AUDIT.md)
- [API Reference](architecture/API_REFERENCE.md)

## Development
- [Contributing](development/CONTRIBUTING.md)
- [Testing](development/TESTING.md)
```

### 2. .env.example
Create template for new users:
```bash
# Copy this to .env and configure

# Paths
SIMSWAP_WEIGHTS_DIR=external/SimSwap/weights
SIMSWAP_DIR=external/SimSwap
ROOP_DIR=external/roop

# Quality Settings
SIMSWAP_MODEL_SIZE=512
DEFAULT_ENGINE=simswap

# Hardware
CUDA_VISIBLE_DEVICES=0

# Logging
LOG_LEVEL=INFO
LOG_DIR=.artifacts/logs
```

### 3. Clean .gitignore
```
# Artifacts
.artifacts/
logs/
tmp/
*.log

# Data
data/outputs/
data/faces/
data/videos/

# Environment
.env
*.env.local

# Python
__pycache__/
*.pyc
.pytest_cache/

# External (configure as needed)
external/SimSwap/
external/roop/
```

---

## Decision Points

### Should We Reorganize?

**YES if**:
- Project will grow significantly
- Multiple developers will contribute
- Documentation is becoming hard to navigate
- Want to follow best practices

**NO if**:
- Project is stable/complete
- Solo developer
- Time is limited
- Working fine as-is

### When to Reorganize?

**Good timing**:
- After major feature (like quality improvements)
- Before next big feature
- When onboarding new developers
- During refactoring sprint

**Bad timing**:
- During active feature development
- Right before release/demo
- When stability is critical

---

## Recommendation

**For this project**:

1. ✅ **Do Phase 1 Now** (Documentation)
   - Low risk, high value
   - Improves quality-improvements branch
   - 1-2 hours work

2. ⏸️ **Defer Phase 2-6** (Code restructuring)
   - Current structure is functional
   - Would require extensive testing
   - Save for future refactoring sprint

3. ✅ **Implement Quick Wins**
   - `docs/README.md`
   - `.env.example`
   - Clean up `.gitignore`
   - 30 minutes work

**Total Immediate Work**: 2-3 hours for meaningful improvement without risk

---

## Next Steps

1. Review this plan
2. Decide which phases to implement
3. Create implementation branch (if doing Phase 2+)
4. Execute Phase 1 (documentation)
5. Test and validate
6. Decide on remaining phases

Would you like me to proceed with Phase 1 (Documentation reorganization)?
