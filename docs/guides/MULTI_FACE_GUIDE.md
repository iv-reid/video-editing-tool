# Multi-Face Identification and Selective Swapping Guide

This guide explains how to use the multi-face identification and selective swapping features to swap specific people in videos with multiple subjects.

## Table of Contents

- [Overview](#overview)
- [When to Use Multi-Face Mode](#when-to-use-multi-face-mode)
- [Complete Workflow](#complete-workflow)
- [Configuration Reference](#configuration-reference)
- [Advanced Usage](#advanced-usage)
- [Troubleshooting](#troubleshooting)

## Overview

The multi-face workflow consists of three stages:

1. **Identify**: Scan the video to detect and cluster faces by identity
2. **Review & Configure**: Edit the JSON manifest to select which faces to swap
3. **Selective Swap**: Execute the swap with your chosen configuration

This approach gives you complete control over which faces are swapped and with what source images.

## When to Use Multi-Face Mode

**Use multi-face mode when:**
- Video contains multiple people
- You want to swap only specific people (not everyone)
- Different people need different source faces
- You want to preview all detected faces before swapping

**Use single mode when:**
- Video has only one person
- You want to swap all faces to the same source
- Quick one-off swap is needed

## Complete Workflow

### Step 1: Identify Faces

Run the face identification scan:

```bash
python run_swap.py \
  --mode identify \
  --target data/source_videos/family_reunion.mp4 \
  --out data/outputs/
```

**Options:**
- `--det-threshold 0.6`: Minimum confidence for face detection (0.1-1.0)
- `--cluster-threshold 0.4`: Similarity threshold for grouping faces (lower = stricter)
- `--min-frames 5`: Minimum appearances for an identity to be included
- `--sample-rate 5`: Process every Nth frame (1 = all frames, higher = faster)
- `--max-frames 1000`: Limit frames processed (useful for testing)

**Output:**
```
data/outputs/
├── family_reunion_faces.jpg      # Visual contact sheet
├── family_reunion_faces.json     # Editable manifest
└── thumbnails/
    ├── identity_0.jpg            # Individual face thumbnails
    ├── identity_1.jpg
    └── ...
```

### Step 2: Review the Manifest

Use the review tool to see what was detected:

```bash
python tools/review_faces.py data/outputs/family_reunion_faces.json
```

**Output Example:**
```
===========================================================================
FACE IDENTIFICATION SUMMARY
===========================================================================
Video: data/source_videos/family_reunion.mp4
Total frames: 3000
Frames analyzed: 600 (sample rate: 5)
FPS: 30.0
Total detections: 450
Unique identities: 4
===========================================================================

DETECTED IDENTITIES
------------------------------------------------
ID              Frames  First   Last    Conf    Swap?   Source Image
------------------------------------------------
identity_0      125     10      2850    0.921   NO      -
identity_1      98      50      2900    0.887   NO      -
identity_2      142     100     2950    0.902   NO      -
identity_3      85      200     2800    0.865   NO      -
------------------------------------------------

⚠ WARNING: No faces marked for swapping!

NEXT STEPS
------------------------------------------------
1. Edit the manifest JSON:
   data/outputs/family_reunion_faces.json

2. For each identity you want to swap:
   - Set "swap": true
   - Provide "source_image": "path/to/adult_face.jpg"

3. Run selective swap:
   python run_swap.py --mode selective \
     --target data/source_videos/family_reunion.mp4 \
     --swap-config data/outputs/family_reunion_faces.json \
     --out data/outputs/result.mp4
------------------------------------------------
```

### Step 3: Edit the Manifest

Open `family_reunion_faces.json` and configure which faces to swap.

**Example manifest structure:**

```json
{
  "video_path": "data/source_videos/family_reunion.mp4",
  "total_frames": 3000,
  "frames_analyzed": 600,
  "sample_rate": 5,
  "fps": 30.0,
  "unique_identities": 4,
  "identities": [
    {
      "id": "identity_0",
      "face_count": 125,
      "frame_indices": [10, 15, 20, ...],
      "thumbnail_path": "thumbnails/identity_0.jpg",
      "avg_confidence": 0.921,
      "first_frame": 10,
      "last_frame": 2850,
      "swap": false,
      "source_image": null
    },
    ...
  ]
}
```

**To swap a face, edit two fields:**

```json
{
  "id": "identity_0",
  ...
  "swap": true,                                    // Enable swapping
  "source_image": "data/faces/adult_john.jpg"     // Provide source face
}
```

**Example: Swap 2 out of 4 people**

```json
{
  "identities": [
    {
      "id": "identity_0",
      "swap": true,
      "source_image": "data/faces/adult_john.jpg"
    },
    {
      "id": "identity_1",
      "swap": false,  // Leave this person unchanged
      "source_image": null
    },
    {
      "id": "identity_2",
      "swap": true,
      "source_image": "data/faces/adult_sarah.jpg"
    },
    {
      "id": "identity_3",
      "swap": false,  // Leave this person unchanged
      "source_image": null
    }
  ]
}
```

### Step 4: Validate Configuration

Run the review tool again with validation:

```bash
python tools/review_faces.py data/outputs/family_reunion_faces.json --validate
```

This checks:
- At least one face is marked for swapping
- All `swap: true` entries have a `source_image`
- All source image files exist

**Example output:**

```
FACES MARKED FOR SWAPPING: 2
------------------------------------------------
identity_0      ✓ Ready
                → data/faces/adult_john.jpg
identity_2      ✓ Ready
                → data/faces/adult_sarah.jpg
------------------------------------------------

✓ VALIDATION PASSED
Manifest is ready for selective swapping.
```

### Step 5: Run Selective Swap

Execute the selective face swap:

**Option A: Multi-source mode (different source for each identity)**

```bash
python run_swap.py \
  --mode selective \
  --target data/source_videos/family_reunion.mp4 \
  --swap-config data/outputs/family_reunion_faces.json \
  --out data/outputs/result.mp4
```

**Option B: Single-source mode (same source for all selected faces)**

```bash
python run_swap.py \
  --mode selective \
  --target data/source_videos/family_reunion.mp4 \
  --swap-config data/outputs/family_reunion_faces.json \
  --source data/faces/adult.jpg \
  --out data/outputs/result.mp4
```

Note: If `--source` is provided, it overrides all `source_image` entries in the manifest.

## Configuration Reference

### Identify Mode Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `--det-threshold` | 0.6 | Face detection confidence (0.1-1.0). Lower = more detections but more false positives |
| `--cluster-threshold` | 0.4 | Face clustering similarity (0.1-1.0). Lower = stricter grouping |
| `--min-frames` | 5 | Minimum appearances for an identity. Filters out fleeting faces |
| `--sample-rate` | 5 | Process every Nth frame. Higher = faster but may miss faces |
| `--max-frames` | None | Maximum frames to process. Useful for testing on long videos |
| `--thumbnail-size` | 150 | Size of face thumbnails in pixels |
| `--grid-cols` | 4 | Contact sheet columns |

### Manifest JSON Fields

| Field | Type | Editable | Description |
|-------|------|----------|-------------|
| `id` | string | No | Unique identifier for this person |
| `face_count` | int | No | Number of frames this person appears in |
| `frame_indices` | array | No | List of frame numbers where detected |
| `thumbnail_path` | string | No | Path to representative face image |
| `avg_confidence` | float | No | Average detection confidence |
| `first_frame` | int | No | First appearance |
| `last_frame` | int | No | Last appearance |
| **`swap`** | **bool** | **Yes** | **Set to `true` to swap this face** |
| **`source_image`** | **string** | **Yes** | **Path to adult face image** |

## Advanced Usage

### Tuning Detection Parameters

**For videos with small faces:**
```bash
--det-threshold 0.4  # Lower threshold to catch smaller faces
--sample-rate 3      # Sample more frequently
```

**For high-quality close-ups:**
```bash
--det-threshold 0.7  # Higher threshold for fewer false positives
--sample-rate 10     # Sample less frequently (faster)
```

**For videos with similar-looking people:**
```bash
--cluster-threshold 0.3  # Stricter clustering to avoid merging similar faces
```

**For videos with the same person in different lighting/angles:**
```bash
--cluster-threshold 0.5  # More lenient to group the same person
```

### Quick Test on Long Videos

Process just the first 500 frames to preview results:

```bash
python run_swap.py \
  --mode identify \
  --target long_video.mp4 \
  --out test/ \
  --max-frames 500 \
  --sample-rate 10
```

### Iterative Refinement

If clustering isn't perfect:

1. Adjust `--cluster-threshold` and re-run identify
2. Manually merge identities by using the same `source_image`
3. Set `swap: false` for misidentified clusters

### Performance Optimization

**Fast scan (may miss some faces):**
```bash
--sample-rate 10 --max-frames 1000
```

**Thorough scan (slower but comprehensive):**
```bash
--sample-rate 1 --det-threshold 0.5
```

**Balanced (recommended for most videos):**
```bash
--sample-rate 5 --det-threshold 0.6
```

## Troubleshooting

### Issue: Too many identities detected

**Cause:** Cluster threshold is too strict, splitting the same person into multiple identities.

**Solution:**
```bash
# Increase cluster threshold (more lenient)
--cluster-threshold 0.5
```

### Issue: Different people grouped as same identity

**Cause:** Cluster threshold is too lenient.

**Solution:**
```bash
# Decrease cluster threshold (stricter)
--cluster-threshold 0.3
```

### Issue: Missing faces that are clearly visible

**Cause:** Detection threshold is too high or sample rate is too sparse.

**Solution:**
```bash
# Lower detection threshold and increase sampling
--det-threshold 0.5 --sample-rate 3
```

### Issue: Many fleeting/false detections

**Cause:** Detection threshold is too low or minimum frames is too low.

**Solution:**
```bash
# Raise detection threshold and minimum frames
--det-threshold 0.7 --min-frames 10
```

### Issue: Selective swap fails with "thumbnail not found"

**Cause:** Thumbnails weren't generated or were moved.

**Solution:**
Re-run the identify step to regenerate thumbnails:
```bash
python run_swap.py --mode identify --target <video> --out <same_output_dir>
```

### Issue: Wrong person swapped in some frames

**Cause:** Face detection in those frames matched a different identity.

**Solution:**
- Lower `--id-thres` in selective swap (more strict matching)
- Adjust cluster threshold and re-run identify
- Use single-face mode for cleaner results

### Issue: Slow performance on long videos

**Solution:**
```bash
# Increase sample rate significantly
--sample-rate 20

# Or process in segments
--max-frames 3000  # First 100 seconds at 30fps
```

## Best Practices

1. **Start with default parameters** and adjust if results aren't satisfactory
2. **Review the contact sheet** before editing the JSON
3. **Use validation** (`--validate`) before running selective swap
4. **Keep source images high quality** - use clear, front-facing photos
5. **Test on a short clip** before processing the full video
6. **Save multiple manifests** for different swap configurations
7. **Check confidence scores** - identities with very low scores may be false detections

## Example Workflows

### Workflow 1: Swap siblings in childhood video

```bash
# 1. Identify
python run_swap.py --mode identify \
  --target siblings_1995.mp4 \
  --out output/ \
  --min-frames 10

# 2. Review
python tools/review_faces.py output/siblings_1995_faces.json

# 3. Edit JSON: swap identity_0 and identity_1
{
  "identity_0": {"swap": true, "source_image": "faces/adult_brother.jpg"},
  "identity_1": {"swap": true, "source_image": "faces/adult_sister.jpg"}
}

# 4. Selective swap
python run_swap.py --mode selective \
  --target siblings_1995.mp4 \
  --swap-config output/siblings_1995_faces.json \
  --out output/siblings_swapped.mp4
```

### Workflow 2: Swap only one person in group video

```bash
# 1. Identify
python run_swap.py --mode identify \
  --target group_photo.mp4 \
  --out output/

# 2. Edit JSON: swap only identity_2
{
  "identity_0": {"swap": false},
  "identity_1": {"swap": false},
  "identity_2": {"swap": true, "source_image": "faces/adult_me.jpg"},
  "identity_3": {"swap": false}
}

# 3. Selective swap
python run_swap.py --mode selective \
  --target group_photo.mp4 \
  --swap-config output/group_photo_faces.json \
  --out output/me_swapped.mp4
```

## Related Documentation

- [Main README](../README.md) - Project overview and setup
- [SETUP.md](setup.md) - Detailed setup instructions
- [Makefile](../Makefile) - Developer shortcuts

## Support

For issues or questions:
1. Check this guide's troubleshooting section
2. Review the example workflows
3. Open an issue on GitHub with your manifest JSON and command
