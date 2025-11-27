# Video Trimming and Extraction Guide

## Overview

This guide explains how to trim videos and extract specific frame ranges from your raw video data along with their corresponding annotations. The process uses the `extract.py` script located in the `utils/` directory.

## What This Process Does

1. **Trims Videos**: Extracts a specific frame range from each video file
2. **Extracts Annotations**: Extracts the corresponding annotation chunks from JSON and TXT files
3. **Preserves Structure**: Maintains the same directory structure as the original data
4. **Per-Video Configuration**: Supports different frame ranges for each video

## Prerequisites

Before running the script, ensure you have:

- **Python 3.x** installed
- **ffmpeg** installed (required for video trimming)
  - Check installation: `which ffmpeg`
  - Install on macOS: `brew install ffmpeg`
- **PyYAML** library installed
  - Install: `pip install pyyaml`
- **config.yaml** file with frame range configurations

## Directory Structure

Your input data should be organized as follows:

```
Keypoint_data/
 ├── task_xxx_export/
 │   ├── seq25.mp4
 │   ├── seq25_annotations.json
 │   └── seq25_annotations.txt
 ├── task_yyy_export/
 │   ├── seq26.mp4
 │   ├── seq26_annotations.json
 │   └── seq26_annotations.txt
 └── ...
```

## Configuration File (config.yaml)

Create a `config.yaml` file in the root directory with your desired frame ranges.

### Option 1: Per-Video Configuration (Recommended)

Each video can have its own frame range:

```yaml
videos:
  seq25.mp4:
    start_frame: 869
    end_frame: 1648
  
  seq26.mp4:
    start_frame: 1118
    end_frame: 1900
  
  seq27.mp4:
    start_frame: 1450
    end_frame: 2210
  
  seq29.mp4:
    start_frame: 691
    end_frame: 1589
```

### Option 2: Default Configuration with Per-Video Overrides

You can set default frame ranges and override specific videos:

```yaml
# Default frame range (used if video not specified in videos section)
start_frame: 1
end_frame: 100

videos:
  seq25.mp4:
    start_frame: 869
    end_frame: 1648
  # Other videos will use default if not specified
```

## How to Run

### Basic Usage

```bash
python3 utils/extract.py Keypoint_data
```

This will:
- Read configurations from `config.yaml` (default)
- Process all subdirectories in `Keypoint_data/`
- Save output to `Extracted_Data/` (default)

### With Custom Config File

```bash
python3 utils/extract.py Keypoint_data --config my_config.yaml
```

### With Custom Output Directory

```bash
python3 utils/extract.py Keypoint_data --output MyCustomOutput
```

### All Options Combined

```bash
python3 utils/extract.py Keypoint_data --config my_config.yaml --output MyCustomOutput
```

## Output Structure

After running the script, you'll get:

```
Extracted_Data/
 ├── task_xxx_export/
 │   ├── seq25.mp4          (trimmed video)
 │   ├── seq25_annotations.json  (extracted annotations)
 │   └── seq25_annotations.txt   (extracted annotations)
 └── task_yyy_export/
     ├── seq26.mp4
     ├── seq26_annotations.json
     └── seq26_annotations.txt
```

## How the Script Works

### Step-by-Step Process

1. **Config Loading** (`load_config()`)
   - Reads the `config.yaml` file
   - Validates configuration structure
   - Supports both default and per-video configurations

2. **Video Discovery** (`find_video_and_annotations()`)
   - Scans each subdirectory
   - Locates video files (`.mp4`)
   - Locates annotation files (`.json` and `.txt`)

3. **Frame Range Resolution** (`get_frame_range_for_video()`)
   - Checks if video has specific configuration
   - Falls back to default if not found
   - Validates frame ranges

4. **FPS Extraction** (`get_fps_from_annotations()`)
   - Reads FPS from annotation text files
   - Used for accurate video trimming

5. **Video Trimming** (`trim_video()`)
   - Uses `ffmpeg` to extract frame range
   - Converts frame indices to time (seconds)
   - Preserves video quality and codec settings

6. **Annotation Extraction** 
   - **Text Annotations** (`extract_txt_annotations()`)
     - Extracts frame range from text files
     - Updates metadata (total frames, start/end frames)
     - Renumbers frames to start from 1
   
   - **JSON Annotations** (`extract_json_annotations()`)
     - Filters frames within the specified range
     - Updates metadata
     - Adjusts frame numbers

### Key Features

- **Frame Numbering**: Output annotations are renumbered to start from frame 1
- **Metadata Updates**: Total frames, start/end frames are updated in output files
- **Error Handling**: Script continues processing even if one video fails
- **Progress Reporting**: Shows detailed progress for each video

## Frame Numbering

- **Input**: Frame numbers are 1-based in your annotation files
- **Output**: Extracted annotations start from frame 1 again
  - Example: If you extract frames 100-200, they become frames 1-100 in output

## Important Notes

1. **Frame Indices**: Frame numbers are 1-based (first frame is 1, not 0)
2. **Inclusive Ranges**: Both start_frame and end_frame are inclusive
   - Example: `start_frame: 100, end_frame: 200` extracts frames 100 through 200 (101 frames total)
3. **Validation**: The script validates that:
   - `start_frame >= 1`
   - `end_frame >= start_frame`
4. **Missing Files**: If a video or annotation file is missing, that subdirectory is skipped with a warning

## Troubleshooting

### Error: "Config file not found"
- Ensure `config.yaml` exists in the current directory
- Or specify path with `--config` argument

### Error: "ffmpeg not found"
- Install ffmpeg: `brew install ffmpeg` (macOS) or `apt-get install ffmpeg` (Linux)

### Warning: "Could not determine FPS"
- Script will use default FPS of 30
- Check that annotation `.txt` files contain FPS information

### Video trimming fails
- Check that frame range is valid (within video length)
- Verify video file is not corrupted
- Check ffmpeg installation

## Example Workflow

1. **Prepare your config.yaml**:
   ```yaml
   videos:
     seq25.mp4:
       start_frame: 869
       end_frame: 1648
   ```

2. **Run the extraction**:
   ```bash
   python3 utils/extract.py Keypoint_data
   ```

3. **Check the output**:
   ```bash
   ls Extracted_Data/task_xxx_export/
   ```

4. **Verify frame count**:
   - Check the extracted video length
   - Verify annotation files have correct frame count (end_frame - start_frame + 1)

## Summary

The `extract.py` script is a powerful tool for extracting specific segments from your video dataset while maintaining proper annotation synchronization. It handles video trimming, annotation extraction, and metadata updates automatically, making it easy to create focused datasets from large video collections.

