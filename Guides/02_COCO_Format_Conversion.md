# COCO Format Conversion Guide

## Overview

This guide explains how to convert your custom annotation format to the standard COCO Keypoint Format. The conversion process uses the `convert_to_coco.py` script located in the `utils/` directory.

## What This Process Does

1. **Extracts Frames**: Extracts individual frames from video files as images
2. **Converts Annotations**: Transforms custom annotation format to COCO keypoint format
3. **Handles Missing Keypoints**: Properly handles frames with missing or incomplete keypoints
4. **Normalizes Coordinates**: Converts normalized coordinates (0-1) to pixel coordinates
5. **Creates COCO Structure**: Generates standard COCO JSON format with proper categories, images, and annotations

## Prerequisites

Before running the script, ensure you have:

- **Python 3.x** installed
- **OpenCV (cv2)** library installed
  - Install: `pip install opencv-python`
- **NumPy** (usually installed with OpenCV)
  - Install: `pip install numpy`

## Input Data Format

The script expects your annotation files in the following format:

```json
{
  "videoName": "seq26.mp4",
  "metadata": {
    "fps": 20,
    "totalFrames": 783
  },
  "frames": [
    {
      "frameNo": 12,
      "annotation": {
        "type": "human",
        "classes": ["bg_bg"],
        "keypoints": [
          {
            "coordinates": {
              "point": {
                "x": 0.49622166246851385,
                "y": 0.5062972292191436
              }
            },
            "label": "em_bolt_2"
          },
          {
            "coordinates": {
              "point": {
                "x": 0.16656171284634755,
                "y": 0.4722921914357683
              }
            },
            "label": "em_bolt_1"
          }
        ]
      }
    }
  ]
}
```

### Key Characteristics of Your Data

- **Normalized Coordinates**: Coordinates range from 0.0 to 1.0 (may occasionally be outside this range)
- **Variable Keypoint Count**: Frames may have 0, 1, 2, or 3 keypoints
- **Random Keypoint Order**: Keypoints may appear in any order in the JSON
- **Missing Keypoints**: Some frames may not have all keypoints

## COCO Format Requirements

The script converts your data to standard COCO keypoint format with:

### Fixed Keypoint Order

All keypoints are standardized to this order:
1. `em_bolt_1`
2. `em_bolt_2`
3. `em_bolt_3`

### Keypoint Format

Each keypoint is represented as: `[x, y, visibility]`
- `x, y`: Pixel coordinates
- `visibility`: 
  - `2` = keypoint is present
  - `0` = keypoint is missing

### Missing Keypoint Handling

If a keypoint is missing in your annotation, it's represented as `[0, 0, 0]` in the COCO format.

### Bounding Boxes

Since your dataset doesn't provide bounding boxes, the script uses full-frame bounding boxes:
```json
"bbox": [0, 0, width, height]
```

## How to Run

### Basic Usage

```bash
python3 utils/convert_to_coco.py \
  --video <path_to_video> \
  --annotation <path_to_annotation_json> \
  --output <output_directory>
```

### Example

```bash
python3 utils/convert_to_coco.py \
  --video Extracted_Data/seq25/seq25.mp4 \
  --annotation Extracted_Data/seq25/seq25_annotations.json \
  --output dataset
```

### With Manual Image Dimensions

If video dimensions cannot be auto-detected:

```bash
python3 utils/convert_to_coco.py \
  --video Extracted_Data/seq25/seq25.mp4 \
  --annotation Extracted_Data/seq25/seq25_annotations.json \
  --output dataset \
  --width 1920 \
  --height 1080
```

### Command Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `--video` | Yes | Path to video file (e.g., `seq25.mp4`) |
| `--annotation` | Yes | Path to annotation JSON file |
| `--output` | Yes | Output directory for COCO dataset |
| `--width` | No | Image width in pixels (auto-detected if not provided) |
| `--height` | No | Image height in pixels (auto-detected if not provided) |

## Output Structure

After running the script, you'll get:

```
<output_directory>/
 ├── images/
 │    ├── seq25_000001.jpg
 │    ├── seq25_000002.jpg
 │    ├── seq25_000003.jpg
 │    └── ...
 └── annotations/
      └── seq25_coco.json
```

### Image Naming Convention

Images are named as: `{video_name}_{frame_number:06d}.jpg`

Example:
- `seq25_000001.jpg` (frame 1)
- `seq25_000123.jpg` (frame 123)
- `seq26_000001.jpg` (frame 1 from different video)

## COCO JSON Structure

The generated COCO JSON file contains:

### 1. Categories

```json
{
  "categories": [
    {
      "id": 1,
      "name": "object",
      "keypoints": ["em_bolt_1", "em_bolt_2", "em_bolt_3"],
      "skeleton": []
    }
  ]
}
```

### 2. Images

For each extracted frame:

```json
{
  "images": [
    {
      "id": 1,
      "file_name": "seq25_000001.jpg",
      "width": 800,
      "height": 600
    }
  ]
}
```

### 3. Annotations

For each frame:

```json
{
  "annotations": [
    {
      "id": 1,
      "image_id": 1,
      "category_id": 1,
      "bbox": [0, 0, 800, 600],
      "num_keypoints": 3,
      "keypoints": [
        150.0, 200.0, 2,  // em_bolt_1: x, y, visibility
        400.0, 300.0, 2,  // em_bolt_2: x, y, visibility
        50.0,  500.0, 2   // em_bolt_3: x, y, visibility
      ]
    }
  ]
}
```

### Complete Example

```json
{
  "info": {
    "description": "COCO Keypoint Dataset converted from seq25.mp4",
    "version": "1.0"
  },
  "licenses": [],
  "categories": [...],
  "images": [...],
  "annotations": [...]
}
```

## How the Script Works

### Step-by-Step Process

1. **Load Annotation JSON** (`convert_annotation_to_coco()`)
   - Reads and parses the annotation JSON file
   - Extracts metadata (FPS, total frames)

2. **Detect Video Dimensions** (`get_video_dimensions()`)
   - Opens video file using OpenCV
   - Reads width and height properties
   - Falls back to manual dimensions if provided

3. **Extract Frames** (`extract_frames_from_video()`)
   - Reads video frame by frame using OpenCV
   - Saves each frame as a JPEG image
   - Creates mapping: frame number → image filename

4. **Build COCO Structure**
   - Creates categories array with fixed keypoint names
   - Builds images array with metadata for each frame
   - Processes annotations frame by frame

5. **Convert Keypoints** (`convert_keypoints_to_coco_format()`)
   - Takes unordered keypoints from your format
   - Reorders them to fixed order: `["em_bolt_1", "em_bolt_2", "em_bolt_3"]`
   - Converts normalized coordinates to pixels
   - Handles missing keypoints

6. **Coordinate Conversion** (`normalize_to_pixel()`)
   - Converts normalized (0-1) coordinates to pixel coordinates
   - Clamps values to valid range [0, 1]
   - Clamps pixel coordinates to image boundaries

7. **Save COCO JSON**
   - Writes final COCO format JSON to annotations directory
   - Includes all metadata, images, and annotations

### Key Functions Explained

#### `normalize_to_pixel(norm_x, norm_y, width, height)`

Converts normalized coordinates to pixel coordinates:
```python
# Input: norm_x=0.5, norm_y=0.5, width=800, height=600
# Output: (400, 300)
```

**Features:**
- Clamps normalized values to [0, 1] range
- Converts to integer pixel coordinates
- Clamps pixels to image boundaries

#### `convert_keypoints_to_coco_format(keypoints_data, width, height)`

Converts your keypoint format to COCO format:

**Input Format:**
```json
[
  {"label": "em_bolt_2", "coordinates": {"point": {"x": 0.5, "y": 0.5}}},
  {"label": "em_bolt_1", "coordinates": {"point": {"x": 0.2, "y": 0.3}}}
]
```

**Output Format:**
```python
[200.0, 180.0, 2,   # em_bolt_1: present
 400.0, 300.0, 2,   # em_bolt_2: present
 0.0,   0.0,   0],  # em_bolt_3: missing
num_keypoints = 2
```

**Process:**
1. Creates lookup dictionary by label
2. Iterates through fixed keypoint order
3. Converts coordinates for present keypoints
4. Inserts [0, 0, 0] for missing keypoints
5. Counts visible keypoints

## Coordinate Conversion Details

### Normalized to Pixel Conversion

Your annotations use normalized coordinates (0.0 to 1.0):
- `x: 0.0` = left edge of image
- `x: 1.0` = right edge of image
- `y: 0.0` = top edge of image
- `y: 1.0` = bottom edge of image

COCO format uses pixel coordinates:
- Origin (0, 0) is at top-left corner
- X increases to the right
- Y increases downward

**Conversion Formula:**
```python
pixel_x = int(normalized_x * image_width)
pixel_y = int(normalized_y * image_height)
```

**Clamping:**
- Normalized coordinates are clamped to [0, 1]
- Pixel coordinates are clamped to [0, width-1] and [0, height-1]

## Handling Missing Keypoints

### Scenario 1: All Keypoints Present
```json
"keypoints": [x1, y1, 2, x2, y2, 2, x3, y3, 2]
"num_keypoints": 3
```

### Scenario 2: One Keypoint Missing
```json
"keypoints": [x1, y1, 2, x2, y2, 2, 0, 0, 0]
"num_keypoints": 2
```

### Scenario 3: All Keypoints Missing
```json
"keypoints": [0, 0, 0, 0, 0, 0, 0, 0, 0]
"num_keypoints": 0
```

## Important Notes

1. **Frame Numbering**: Frame numbers in your annotations are 1-based (first frame is 1)
2. **Keypoint Order**: Always fixed to `["em_bolt_1", "em_bolt_2", "em_bolt_3"]` regardless of input order
3. **Visibility Flags**: 
   - `2` = keypoint is visible/present
   - `0` = keypoint is not visible/missing
4. **Bounding Boxes**: Always `[0, 0, width, height]` (full frame)
5. **Coordinate Clamping**: All coordinates are clamped to valid image boundaries
6. **Missing Frames**: If a frame number in annotations doesn't exist in video, it's skipped with a warning

## Troubleshooting

### Error: "Could not open video file"
- Check that video file path is correct
- Verify video file is not corrupted
- Ensure you have read permissions

### Error: "Could not get video dimensions"
- Video file may be corrupted
- Try providing `--width` and `--height` manually
- Check that OpenCV can read the video

### Warning: "Frame X not found in video"
- Annotation has frame number that doesn't exist in video
- Frame is skipped from output
- Check frame range in annotations matches video length

### Images are not being saved
- Check write permissions on output directory
- Ensure sufficient disk space
- Verify OpenCV can write JPEG files

## Example Workflow

1. **Prepare your data**:
   - Video file: `Extracted_Data/seq25/seq25.mp4`
   - Annotation: `Extracted_Data/seq25/seq25_annotations.json`

2. **Run conversion**:
   ```bash
   python3 utils/convert_to_coco.py \
     --video Extracted_Data/seq25/seq25.mp4 \
     --annotation Extracted_Data/seq25/seq25_annotations.json \
     --output dataset
   ```

3. **Check output**:
   ```bash
   ls dataset/images/          # Should see extracted frames
   ls dataset/annotations/     # Should see seq25_coco.json
   ```

4. **Verify COCO JSON**:
   ```bash
   # Check structure
   python3 -c "import json; data=json.load(open('dataset/annotations/seq25_coco.json')); print(f\"Images: {len(data['images'])}, Annotations: {len(data['annotations'])}\")"
   ```

## Output Summary

After successful conversion, the script prints:

```
============================================================
Conversion Summary:
============================================================
  Video: seq25.mp4
  Images extracted: 780
  Annotations created: 780
  Images directory: dataset/images
  COCO JSON: dataset/annotations/seq25_coco.json
  Frames with keypoints: 464/780
```

This shows:
- Total frames extracted
- Total annotations created
- Number of frames that actually contain keypoints

## Summary

The `convert_to_coco.py` script provides a complete conversion pipeline from your custom annotation format to the standard COCO keypoint format. It handles coordinate conversion, missing keypoints, frame extraction, and generates a properly structured COCO dataset ready for training keypoint detection models.

