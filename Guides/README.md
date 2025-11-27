# Guides Directory

This directory contains comprehensive guides for the video processing and annotation conversion pipeline.

## Available Guides

### 1. [Video Trimming and Extraction](./01_Video_Trimming_and_Extraction.md)

Learn how to:
- Trim videos to extract specific frame ranges
- Extract corresponding annotations (JSON and TXT)
- Configure per-video frame ranges
- Use the `extract.py` script

**When to use**: When you need to extract specific segments from your raw video data.

### 2. [COCO Format Conversion](./02_COCO_Format_Conversion.md)

Learn how to:
- Convert custom annotation format to COCO keypoint format
- Extract frames from videos as images
- Handle normalized coordinates and missing keypoints
- Use the `convert_to_coco.py` script

**When to use**: When you need to prepare your data for training with frameworks that use COCO format (e.g., RTMPose, MMDetection).

## Workflow Overview

The typical workflow follows these steps:

```
Raw Videos (Keypoint_data/)
    ↓
[1. Extract specific frame ranges]
    ↓
Trimmed Videos + Annotations (Extracted_Data/)
    ↓
[2. Convert to COCO format]
    ↓
COCO Dataset (dataset/)
    ├── images/
    └── annotations/
```

## Quick Start

### Step 1: Extract Frame Ranges

```bash
# Configure frame ranges in config.yaml, then:
python3 utils/extract.py Keypoint_data
```

See [Video Trimming and Extraction Guide](./01_Video_Trimming_and_Extraction.md) for details.

### Step 2: Convert to COCO Format

```bash
python3 utils/convert_to_coco.py \
  --video Extracted_Data/seq25/seq25.mp4 \
  --annotation Extracted_Data/seq25/seq25_annotations.json \
  --output dataset
```

See [COCO Format Conversion Guide](./02_COCO_Format_Conversion.md) for details.

## Scripts Location

All scripts are located in the `utils/` directory:
- `utils/extract.py` - Video trimming and extraction
- `utils/convert_to_coco.py` - COCO format conversion

## Need Help?

Refer to the individual guides for:
- Detailed explanations
- Troubleshooting tips
- Examples and use cases
- Command-line options

