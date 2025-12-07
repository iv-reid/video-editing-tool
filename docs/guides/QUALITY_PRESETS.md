# Quality Preset Configurations

This guide provides optimized parameter presets for different quality/speed requirements.

---

## Quick Reference

| Preset | Use Case | Quality | Speed | Settings |
|--------|----------|---------|-------|----------|
| **Best** | Final production, high quality output | ⭐⭐⭐⭐⭐ | 🐌 Slow | 512 model, every frame, masking enabled |
| **Balanced** | Recommended default | ⭐⭐⭐⭐ | 🚶 Normal | 512 model, every 3rd frame, masking enabled |
| **Fast** | Quick testing, previews | ⭐⭐ | 🏃 Fast | 224 model, every 10th frame |

---

## Preset Details

### 1. Best Quality (Production)

**Use when**: Creating final output, professional use, maximum quality required

**Trade-offs**: Slowest processing, highest GPU memory usage

#### Identify Phase
```bash
python run_swap.py \
  --mode identify \
  --target video.mp4 \
  --out output/ \
  --sample-rate 1 \           # Process every frame
  --det-threshold 0.5 \        # Lower threshold catches more faces
  --min-frames 3 \             # Include brief appearances
  --cluster-threshold 0.35     # Strict identity separation
```

**Parameters Explained:**
- `sample-rate 1`: Analyzes every single frame (no skipping)
- `det-threshold 0.5`: More permissive detection (vs 0.6 default)
- `min-frames 3`: Include identities appearing only briefly
- `cluster-threshold 0.35`: Stricter clustering (less likely to merge similar faces)

**Expected Processing Time**: ~30-60 seconds per minute of video

---

#### Swap Phase
```bash
python run_swap.py \
  --mode selective \
  --target video.mp4 \
  --swap-config output/manifest.json \
  --out result.mp4 \
  --simswap-size 512 \         # High resolution model
  --use-mask \                 # Enable face masking
  --id-thres 0.10              # Very strict face matching
```

**Parameters Explained:**
- `simswap-size 512`: Maximum quality (requires 512 model checkpoint)
- `use-mask`: Natural edge blending (enabled by default now)
- `id-thres 0.10`: Only swap very confident matches

**Expected Processing Time**: ~2-5 minutes per minute of video (GPU dependent)

**Total Pipeline**: ~3-6 minutes per minute of input video

---

### 2. Balanced Quality (Recommended Default)

**Use when**: General use, good quality needed but time-conscious

**Trade-offs**: Good quality with reasonable processing time

#### Identify Phase
```bash
python run_swap.py \
  --mode identify \
  --target video.mp4 \
  --out output/ \
  --sample-rate 3 \            # Every 3rd frame (NEW DEFAULT)
  --det-threshold 0.55 \       # Balanced detection
  --min-frames 5              # Filter very brief appearances
```

**Parameters Explained:**
- `sample-rate 3`: Good coverage without processing every frame
- `det-threshold 0.55`: Slightly more permissive than default 0.6
- `min-frames 5`: Default - filters out transient detections

**Expected Processing Time**: ~15-20 seconds per minute of video

---

#### Swap Phase
```bash
python run_swap.py \
  --mode selective \
  --target video.mp4 \
  --swap-config output/manifest.json \
  --out result.mp4 \
  --simswap-size 512 \         # High quality (when 512 model available)
  --use-mask \                 # Natural blending (default)
  --id-thres 0.12              # Default - good balance
```

**Parameters Explained:**
- Uses defaults which are now optimized for quality
- `id-thres 0.12`: Current default is well-tuned

**Expected Processing Time**: ~2-4 minutes per minute of video

**Total Pipeline**: ~2.5-4.5 minutes per minute of input video

**Note**: This is the **new default** configuration after quality improvements.

---

### 3. Fast Preview

**Use when**: Quick tests, parameter tuning, previews

**Trade-offs**: Lower quality but fast iteration

#### Identify Phase
```bash
python run_swap.py \
  --mode identify \
  --target video.mp4 \
  --out output/ \
  --sample-rate 10 \           # Every 10th frame
  --det-threshold 0.7 \        # Higher threshold (fewer detections)
  --min-frames 10 \            # Only frequent faces
  --max-frames 300             # Limit total frames processed
```

**Parameters Explained:**
- `sample-rate 10`: Skip most frames
- `det-threshold 0.7`: Only high-confidence detections
- `min-frames 10`: Filters out infrequent appearances
- `max-frames 300`: Stop after 300 frames (~10s at 30fps)

**Expected Processing Time**: ~5-10 seconds per minute of video

---

#### Swap Phase
```bash
python run_swap.py \
  --mode selective \
  --target video.mp4 \
  --swap-config output/manifest.json \
  --out result.mp4 \
  --simswap-size 224 \         # Lower resolution (faster)
  --id-thres 0.20              # Loose matching (swap more)
  # Note: --use-mask can be omitted for even faster processing
```

**Parameters Explained:**
- `simswap-size 224`: Faster inference, lower quality
- `id-thres 0.20`: More permissive matching
- No `--use-mask`: Skip masking for speed

**Expected Processing Time**: ~30-60 seconds per minute of video

**Total Pipeline**: ~45-90 seconds per minute of input video

**Warning**: Preview quality only - not suitable for final output

---

## Parameter Tuning Guide

### When to adjust parameters:

#### Increase `sample-rate` (5, 7, 10) if:
- ✅ Video has static scenes
- ✅ Same faces appear consistently
- ✅ Processing time is too slow
- ✅ Just need identity list (not perfect coverage)

#### Decrease `sample-rate` (1, 2) if:
- ✅ Fast-paced video with quick cuts
- ✅ Faces change angles frequently
- ✅ Need to catch every variation
- ✅ Missing some identity instances

---

#### Decrease `det-threshold` (0.4, 0.5) if:
- ✅ Missing faces in low light
- ✅ Profile shots not detected
- ✅ Distant faces missed

#### Increase `det-threshold` (0.7, 0.8) if:
- ✅ Too many false positives
- ✅ Non-face objects detected
- ✅ Background noise in results

---

#### Decrease `id-thres` (0.08, 0.10) if:
- ✅ Swapping wrong faces
- ✅ Similar-looking people mixed
- ✅ Quality over coverage needed

#### Increase `id-thres` (0.15, 0.20) if:
- ✅ Some frames not swapping
- ✅ Face at extreme angles skipped
- ✅ Lighting variations causing misses

---

#### Decrease `cluster-threshold` (0.3, 0.35) if:
- ✅ Different people grouped together
- ✅ Twins or siblings merged
- ✅ Need stricter identity separation

#### Increase `cluster-threshold` (0.45, 0.5) if:
- ✅ Same person split into multiple identities
- ✅ Lighting/angle changes creating duplicates
- ✅ Want to merge similar faces

---

## Scenario-Based Recommendations

### Scenario 1: Family Video (Multiple Similar Faces)
```bash
# Identify
--sample-rate 2              # More coverage
--cluster-threshold 0.35     # Stricter clustering (family resemblance)
--min-frames 5

# Swap
--simswap-size 512
--use-mask
--id-thres 0.10             # Strict matching
```

---

### Scenario 2: Professional Interview (High Quality Required)
```bash
# Identify
--sample-rate 1             # Every frame
--det-threshold 0.5
--min-frames 3

# Swap
--simswap-size 512
--use-mask
--id-thres 0.10
```

---

### Scenario 3: Music Video (Fast Cuts, Many Extras)
```bash
# Identify
--sample-rate 2             # Catch quick appearances
--det-threshold 0.6
--min-frames 2              # Include brief shots
--cluster-threshold 0.40

# Swap
--simswap-size 512
--use-mask
--id-thres 0.12
```

---

### Scenario 4: Testing/Development
```bash
# Identify
--sample-rate 15            # Very sparse
--max-frames 200            # Limit processing
--det-threshold 0.7

# Swap
--simswap-size 224          # Fast model
--id-thres 0.25
# Omit --use-mask for speed
```

---

## Quality Checklist

Before finalizing output, verify:

- [ ] All intended identities detected in contact sheet?
- [ ] No duplicate identities (same person listed twice)?
- [ ] No merged identities (different people combined)?
- [ ] Sufficient frame coverage for each identity?
- [ ] Source images are high quality and well-lit?
- [ ] Review output video for:
  - [ ] Natural face blending
  - [ ] Consistent swaps across frames
  - [ ] No flickering or temporal artifacts
  - [ ] Correct identity swaps (no mix-ups)

---

## Performance Benchmarks

Approximate processing times on RTX 3080 GPU:

| Preset | 1 min video | 5 min video | 30 min video |
|--------|-------------|-------------|--------------|
| Best | 3-6 min | 15-30 min | 1.5-3 hours |
| Balanced | 2.5-4.5 min | 12-22 min | 1.25-2.25 hours |
| Fast | 45-90 sec | 4-7 min | 22-42 min |

**Note**: Times vary based on:
- GPU model and VRAM
- Video resolution (1080p vs 4K)
- Number of faces per frame
- Scene complexity

---

## Conclusion

**For most users**: Start with **Balanced** preset (new defaults)
**For production**: Use **Best Quality** preset
**For testing**: Use **Fast Preview** preset

Remember: You can always re-run just the swap phase with different parameters if the identify phase results are good. The identify phase (face detection) only needs to be done once per video.
