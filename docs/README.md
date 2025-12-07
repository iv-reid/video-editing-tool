# Documentation Index

Complete documentation for the Family Face Swap project with multi-face selective swapping capabilities.

---

## 📚 Getting Started

**New to the project?** Start here:

1. **[Installation Guide](setup/INSTALLATION.md)** - Complete setup instructions
2. **[Model Setup](setup/MODELS.md)** - Download and configure SimSwap models
3. **[Quick Start](../README.md#quick-start)** - Run your first face swap

---

## 👥 User Guides

Step-by-step guides for common workflows:

- **[Multi-Face Workflow](guides/MULTI_FACE_GUIDE.md)** - Identify, review, and selectively swap multiple faces
  - Complete 3-step workflow (identify → review → swap)
  - Manual face selection and configuration
  - Best practices and examples

- **[Quality Presets](guides/QUALITY_PRESETS.md)** - Optimize for quality or speed
  - Best/Balanced/Fast configurations
  - Parameter tuning guide
  - Scenario-based recommendations

---

## 🏗️ Architecture & Design

Technical documentation for understanding the system:

- **[Quality Improvement Audit](architecture/QUALITY_IMPROVEMENT_AUDIT.md)** - Complete quality analysis
  - 8 tunable parameters identified
  - 10 improvement opportunities
  - Benchmarking framework
  - Quality vs speed trade-offs

- **[Reorganization Plan](architecture/REORGANIZATION_PLAN.md)** - Project structure improvements
  - Current structure analysis
  - Proposed reorganization
  - Migration strategy

---

## ⚙️ Setup & Configuration

Installation and model setup:

- **[Installation](setup/INSTALLATION.md)** - Environment setup and dependencies
  - Windows/Linux/macOS instructions
  - Conda environment setup
  - Troubleshooting common issues

- **[Model Setup](setup/MODELS.md)** - Download and configure models
  - 512 model (professional quality)
  - 224 model (faster processing)
  - Automatic model selection
  - Performance benchmarks

---

## 🛠️ Development

For contributors and developers:

- **[Test Results](development/TEST_RESULTS.md)** - Validation and test outputs
- **[Installation Complete](development/INSTALLATION_COMPLETE.md)** - Setup verification
- **[Ready to Use](development/READY_TO_USE.md)** - Final checklist

---

## 📖 Quick Reference

### Common Tasks

| Task | Guide | Command |
|------|-------|---------|
| Identify faces | [Multi-Face Guide](guides/MULTI_FACE_GUIDE.md#step-1-identify) | `--mode identify` |
| Review faces | [Multi-Face Guide](guides/MULTI_FACE_GUIDE.md#step-2-review) | `tools/review_faces.py` |
| Selective swap | [Multi-Face Guide](guides/MULTI_FACE_GUIDE.md#step-3-swap) | `--mode selective` |
| Quality optimization | [Quality Presets](guides/QUALITY_PRESETS.md) | See presets |

### Key Concepts

- **Identity**: A unique person tracked across video frames
- **Manifest**: JSON file with face metadata and swap configuration
- **Selective Swap**: Swap only specific faces, leave others unchanged
- **Quality Presets**: Pre-configured parameter sets (Best/Balanced/Fast)

---

## 🎯 Documentation by Use Case

### I want to...

**...swap faces in a video with one person**
→ See [README Quick Start](../README.md#quick-start) (Single mode)

**...swap multiple people's faces selectively**
→ See [Multi-Face Workflow Guide](guides/MULTI_FACE_GUIDE.md)

**...get the best quality possible**
→ See [Quality Presets - Best Quality](guides/QUALITY_PRESETS.md#1-best-quality-production)

**...process videos quickly for testing**
→ See [Quality Presets - Fast Preview](guides/QUALITY_PRESETS.md#3-fast-preview)

**...understand the architecture**
→ See [Quality Audit](architecture/QUALITY_IMPROVEMENT_AUDIT.md#architecture-overview)

**...contribute to the project**
→ See main [README Contributing](../README.md#contributing)

**...troubleshoot issues**
→ See [Installation Guide - Troubleshooting](setup/INSTALLATION.md#troubleshooting)

---

## 📊 Documentation Statistics

- **Total Guides**: 2 user guides
- **Technical Docs**: 2 architecture documents
- **Setup Docs**: 2 installation guides
- **Development Docs**: 3 reference documents
- **Total Pages**: 2000+ lines of documentation

---

## 🔗 External Resources

- **SimSwap**: https://github.com/neuralchen/SimSwap
- **ROOP**: https://github.com/s0md3v/roop
- **InsightFace**: https://github.com/deepinsight/insightface

---

## 📝 Documentation Updates

This documentation was reorganized on 2025-10-25 for better clarity and navigation.

**Previous Locations** (for reference):
- Guides were in `docs/` root
- No clear categorization
- Hard to navigate for new users

**New Structure**:
- `guides/` - User-facing guides
- `architecture/` - Technical documentation
- `setup/` - Installation and configuration
- `development/` - Developer reference

All cross-references have been updated to reflect the new structure.

---

**Questions or issues?** See the main [README](../README.md) or open an issue on GitHub.
