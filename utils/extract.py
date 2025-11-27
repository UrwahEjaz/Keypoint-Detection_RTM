#!/usr/bin/env python3
"""
Video and annotation extraction script.

This script extracts a specified frame range from videos and their corresponding
annotations based on configuration settings.
"""

import os
import json
import argparse
import yaml
from pathlib import Path
from typing import Tuple, Dict, Optional
import subprocess


def load_config(config_path: str = "config.yaml") -> Dict:
    """Load configuration from YAML file."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    # Validate config structure
    if not config:
        raise ValueError("Config file is empty")
    
    # Check if default frame range exists (for backward compatibility)
    has_default = 'start_frame' in config and 'end_frame' in config
    has_videos = 'videos' in config and isinstance(config['videos'], dict)
    
    if not has_default and not has_videos:
        raise ValueError("Config must contain either default 'start_frame' and 'end_frame' keys, or a 'videos' section")
    
    return config


def get_frame_range_for_video(config: Dict, video_name: str) -> Tuple[int, int]:
    """
    Get frame range for a specific video from config.
    
    Args:
        config: Configuration dictionary
        video_name: Name of the video file (e.g., 'seq25.mp4')
    
    Returns:
        Tuple of (start_frame, end_frame)
    """
    # First check if there's a per-video configuration
    if 'videos' in config and isinstance(config['videos'], dict):
        if video_name in config['videos']:
            video_config = config['videos'][video_name]
            if 'start_frame' in video_config and 'end_frame' in video_config:
                return int(video_config['start_frame']), int(video_config['end_frame'])
    
    # Fall back to default if no per-video config found
    if 'start_frame' in config and 'end_frame' in config:
        return int(config['start_frame']), int(config['end_frame'])
    
    raise ValueError(f"No frame range configuration found for video {video_name} and no default configuration")


def get_fps_from_annotations(annotation_txt_path: str) -> Optional[int]:
    """Extract FPS from annotation text file."""
    try:
        with open(annotation_txt_path, 'r') as f:
            for line in f:
                if line.startswith('FPS:'):
                    fps = int(line.split(':')[1].strip())
                    return fps
    except Exception as e:
        print(f"Warning: Could not extract FPS from {annotation_txt_path}: {e}")
    return None


def get_total_frames_from_annotations(annotation_txt_path: str) -> Optional[int]:
    """Extract total frames from annotation text file."""
    try:
        with open(annotation_txt_path, 'r') as f:
            for line in f:
                if line.startswith('Total Frames:'):
                    total_frames = int(line.split(':')[1].strip())
                    return total_frames
    except Exception as e:
        print(f"Warning: Could not extract total frames from {annotation_txt_path}: {e}")
    return None


def trim_video(input_video_path: str, output_video_path: str, 
               start_frame: int, end_frame: int, fps: int) -> bool:
    """
    Trim video using ffmpeg.
    
    Args:
        input_video_path: Path to input video
        output_video_path: Path to output video
        start_frame: Starting frame index (1-based)
        end_frame: Ending frame index (1-based, inclusive)
        fps: Frames per second of the video
    
    Returns:
        True if successful, False otherwise
    """
    try:
        # Convert frame indices to time (ffmpeg uses 0-based frame indexing for -ss, 
        # but we'll use time-based seeking for accuracy)
        start_time = (start_frame - 1) / fps
        duration = (end_frame - start_frame + 1) / fps
        
        # Use ffmpeg to trim video
        # -ss: start time, -t: duration, -c copy: copy codec (faster) or re-encode if needed
        # -avoid_negative_ts make_zero: handle timestamps properly
        cmd = [
            'ffmpeg',
            '-i', input_video_path,
            '-ss', str(start_time),
            '-t', str(duration),
            '-c:v', 'libx264',  # Re-encode to ensure proper trimming
            '-c:a', 'copy',      # Copy audio codec
            '-avoid_negative_ts', 'make_zero',
            '-y',  # Overwrite output file
            output_video_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"Error trimming video: {result.stderr}")
            return False
        
        return True
    except Exception as e:
        print(f"Error trimming video {input_video_path}: {e}")
        return False


def extract_txt_annotations(input_txt_path: str, output_txt_path: str,
                           start_frame: int, end_frame: int) -> bool:
    """
    Extract annotation chunk from text file.
    
    Args:
        input_txt_path: Path to input annotation text file
        output_txt_path: Path to output annotation text file
        start_frame: Starting frame index (1-based)
        end_frame: Ending frame index (1-based, inclusive)
    
    Returns:
        True if successful, False otherwise
    """
    try:
        with open(input_txt_path, 'r') as f:
            lines = f.readlines()
        
        # Find where annotations start (after metadata section)
        annotation_start_idx = None
        metadata_lines = []
        
        for i, line in enumerate(lines):
            if line.strip().startswith('# Annotations'):
                annotation_start_idx = i + 1
                metadata_lines = lines[:i + 1]
                break
        
        if annotation_start_idx is None:
            print(f"Warning: Could not find annotation section in {input_txt_path}")
            return False
        
        # Parse annotations
        annotations = []
        for line in lines[annotation_start_idx:]:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # Format: FrameNo:verb,noun,state,visibility
            if ':' in line:
                frame_str = line.split(':')[0].strip()
                try:
                    frame_no = int(frame_str)
                    if start_frame <= frame_no <= end_frame:
                        annotations.append(line)
                except ValueError:
                    continue
        
        # Get metadata to update
        fps = get_fps_from_annotations(input_txt_path)
        total_frames_original = get_total_frames_from_annotations(input_txt_path)
        
        # Write output file
        with open(output_txt_path, 'w') as f:
            # Write metadata header
            for line in metadata_lines:
                if line.startswith('Total Frames:'):
                    total_frames_new = end_frame - start_frame + 1
                    f.write(f"Total Frames: {total_frames_new}\n")
                elif line.startswith('Start Frames:'):
                    f.write(f"Start Frames: {start_frame}\n")
                elif line.startswith('End Frames:'):
                    f.write(f"End Frames: {end_frame}\n")
                elif line.startswith('Total Frames Trimmed Version:'):
                    total_frames_new = end_frame - start_frame + 1
                    f.write(f"Total Frames Trimmed Version: {total_frames_new}\n")
                else:
                    f.write(line)
            
            # Write annotations with adjusted frame numbers
            for annotation in annotations:
                # Adjust frame numbers to start from 1
                parts = annotation.split(':', 1)
                if len(parts) == 2:
                    original_frame = int(parts[0].strip())
                    new_frame = original_frame - start_frame + 1
                    f.write(f"{new_frame}:{parts[1]}\n")
        
        return True
    except Exception as e:
        print(f"Error extracting text annotations from {input_txt_path}: {e}")
        return False


def extract_json_annotations(input_json_path: str, output_json_path: str,
                            start_frame: int, end_frame: int) -> bool:
    """
    Extract annotation chunk from JSON file.
    
    Args:
        input_json_path: Path to input annotation JSON file
        output_json_path: Path to output annotation JSON file
        start_frame: Starting frame index (1-based)
        end_frame: Ending frame index (1-based, inclusive)
    
    Returns:
        True if successful, False otherwise
    """
    try:
        with open(input_json_path, 'r') as f:
            data = json.load(f)
        
        # Extract frames in the specified range
        filtered_frames = []
        for frame_data in data.get('frames', []):
            frame_no = frame_data.get('frameNo', 0)
            if start_frame <= frame_no <= end_frame:
                # Adjust frame number to start from 1
                frame_data_copy = frame_data.copy()
                frame_data_copy['frameNo'] = frame_no - start_frame + 1
                filtered_frames.append(frame_data_copy)
        
        # Update metadata
        output_data = data.copy()
        output_data['frames'] = filtered_frames
        if 'metadata' in output_data:
            output_data['metadata']['totalFrames'] = end_frame - start_frame + 1
            output_data['metadata']['segmentStart'] = 1
            output_data['metadata']['segmentEnd'] = end_frame - start_frame + 1
        
        # Write output JSON
        with open(output_json_path, 'w') as f:
            json.dump(output_data, f, indent=2)
        
        return True
    except Exception as e:
        print(f"Error extracting JSON annotations from {input_json_path}: {e}")
        return False


def find_video_and_annotations(subdir_path: Path) -> Tuple[Optional[Path], Optional[Path], Optional[Path]]:
    """
    Find video and annotation files in a subdirectory.
    
    Returns:
        Tuple of (video_path, json_annotation_path, txt_annotation_path)
    """
    video_path = None
    json_annotation_path = None
    txt_annotation_path = None
    
    for file in subdir_path.iterdir():
        if file.is_file():
            if file.suffix == '.mp4':
                video_path = file
            elif file.suffix == '.json' and 'annotation' in file.name.lower():
                json_annotation_path = file
            elif file.suffix == '.txt' and 'annotation' in file.name.lower():
                txt_annotation_path = file
    
    return video_path, json_annotation_path, txt_annotation_path


def process_subdirectory(subdir_path: Path, output_base_dir: Path, 
                        config: Dict) -> bool:
    """
    Process a single subdirectory: trim video and extract annotations.
    
    Returns:
        True if successful, False otherwise
    """
    print(f"\nProcessing: {subdir_path.name}")
    
    # Find video and annotation files
    video_path, json_annotation_path, txt_annotation_path = find_video_and_annotations(subdir_path)
    
    if not video_path:
        print(f"  Warning: No video file found in {subdir_path}")
        return False
    
    # Get frame range for this specific video
    video_name = video_path.name
    try:
        start_frame, end_frame = get_frame_range_for_video(config, video_name)
        
        # Validate frame range
        if start_frame < 1:
            print(f"  Error: start_frame must be >= 1, got {start_frame}")
            return False
        if end_frame < start_frame:
            print(f"  Error: end_frame ({end_frame}) must be >= start_frame ({start_frame})")
            return False
        
        print(f"  Using frame range for {video_name}: {start_frame} to {end_frame}")
    except Exception as e:
        print(f"  Error: {e}")
        return False
    
    # Get FPS from annotation file
    fps = None
    if txt_annotation_path:
        fps = get_fps_from_annotations(str(txt_annotation_path))
    
    if not fps:
        print(f"  Warning: Could not determine FPS, using default 30")
        fps = 30
    
    # Create output subdirectory
    output_subdir = output_base_dir / subdir_path.name
    output_subdir.mkdir(parents=True, exist_ok=True)
    
    # Determine output video path
    output_video_path = output_subdir / video_path.name
    
    # Trim video
    print(f"  Trimming video from frame {start_frame} to {end_frame}...")
    if not trim_video(str(video_path), str(output_video_path), start_frame, end_frame, fps):
        print(f"  Error: Failed to trim video")
        return False
    print(f"  Video trimmed successfully")
    
    # Extract text annotations
    if txt_annotation_path:
        output_txt_path = output_subdir / txt_annotation_path.name
        print(f"  Extracting text annotations...")
        if extract_txt_annotations(str(txt_annotation_path), str(output_txt_path), 
                                  start_frame, end_frame):
            print(f"  Text annotations extracted successfully")
        else:
            print(f"  Warning: Failed to extract text annotations")
    
    # Extract JSON annotations
    if json_annotation_path:
        output_json_path = output_subdir / json_annotation_path.name
        print(f"  Extracting JSON annotations...")
        if extract_json_annotations(str(json_annotation_path), str(output_json_path),
                                   start_frame, end_frame):
            print(f"  JSON annotations extracted successfully")
        else:
            print(f"  Warning: Failed to extract JSON annotations")
    
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Extract video and annotation chunks based on frame range"
    )
    parser.add_argument(
        'keypoint_data_path',
        type=str,
        help='Path to the Keypoint_data directory'
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to config.yaml file (default: config.yaml)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='Extracted_Data',
        help='Output directory name (default: Extracted_Data)'
    )
    
    args = parser.parse_args()
    
    # Validate input directory
    keypoint_data_path = Path(args.keypoint_data_path)
    if not keypoint_data_path.exists() or not keypoint_data_path.is_dir():
        print(f"Error: Keypoint_data directory not found: {keypoint_data_path}")
        return 1
    
    # Load config
    try:
        config = load_config(args.config)
        print(f"Loaded config from {args.config}")
        if 'videos' in config:
            print(f"Found per-video configurations for {len(config['videos'])} videos")
        if 'start_frame' in config and 'end_frame' in config:
            print(f"Default frame range: {config['start_frame']} to {config['end_frame']}")
    except Exception as e:
        print(f"Error loading config: {e}")
        return 1
    
    # Create output directory
    output_base_dir = Path(args.output)
    output_base_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {output_base_dir.absolute()}")
    
    # Process each subdirectory
    subdirs = [d for d in keypoint_data_path.iterdir() if d.is_dir() and not d.name.startswith('.')]
    
    if not subdirs:
        print(f"Warning: No subdirectories found in {keypoint_data_path}")
        return 1
    
    print(f"Found {len(subdirs)} subdirectories to process")
    
    success_count = 0
    for subdir in subdirs:
        if process_subdirectory(subdir, output_base_dir, config):
            success_count += 1
    
    print(f"\n{'='*60}")
    print(f"Processing complete: {success_count}/{len(subdirs)} subdirectories processed successfully")
    print(f"{'='*60}")
    
    return 0 if success_count == len(subdirs) else 1


if __name__ == '__main__':
    exit(main())



# command to run the script
# Use a different config file
# python3 utils/extract.py Keypoint_data --config my_config.yaml

# # Use a different output directory
# python3 utils/extract.py Keypoint_data --output Extracted_Data

# # Both options combined
# python3 utils/extract.py Keypoint_data --config my_config.yaml --output Extracted_Data
