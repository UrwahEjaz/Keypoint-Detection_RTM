#!/usr/bin/env python3
"""
Convert custom annotation format to COCO Keypoint Format.

This script reads video files and their annotation JSON files, extracts frames,
and converts annotations to COCO keypoint format.
"""

import json
import argparse
import cv2
import os
import warnings
from pathlib import Path
from typing import Dict, List, Tuple, Optional


# Fixed keypoint order for COCO format
KEYPOINT_ORDER = ["em_bolt_1", "em_bolt_2", "em_bolt_3"]

# Visibility flags
VISIBILITY_PRESENT = 2
VISIBILITY_MISSING = 0


def clamp_value(value: float, min_val: float, max_val: float) -> float:
    """Clamp a value between min and max."""
    return max(min_val, min(max_val, value))


def normalize_to_pixel(norm_x: float, norm_y: float, width: int, height: int) -> Tuple[int, int]:
    """
    Convert normalized coordinates (0-1) to pixel coordinates.
    Clamps values to image boundaries.
    """
    # Clamp normalized coordinates to [0, 1]
    norm_x = clamp_value(norm_x, 0.0, 1.0)
    norm_y = clamp_value(norm_y, 0.0, 1.0)
    
    # Convert to pixel coordinates
    pixel_x = int(norm_x * width)
    pixel_y = int(norm_y * height)
    
    # Clamp to image boundaries (safety check)
    pixel_x = clamp_value(pixel_x, 0, width - 1)
    pixel_y = clamp_value(pixel_y, 0, height - 1)
    
    return pixel_x, pixel_y


def get_video_dimensions(video_path: str) -> Tuple[int, int]:
    """Get video width and height."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_path}")
    
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    
    return width, height


def extract_frames_from_video(video_path: str, output_images_dir: Path, 
                              video_name: str) -> Dict[int, str]:
    """
    Extract frames from video and save as images.
    
    Returns:
        Dictionary mapping frame numbers (1-based) to image file paths
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_path}")
    
    frame_map = {}
    frame_count = 0
    
    # Get video name without extension for file naming
    video_base = Path(video_name).stem
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        # Frame numbers are 1-based in the annotations
        frame_number = frame_count
        
        # Create filename: seq26_000001.jpg
        image_filename = f"{video_base}_{frame_number:06d}.jpg"
        image_path = output_images_dir / image_filename
        
        # Save frame as image
        cv2.imwrite(str(image_path), frame)
        frame_map[frame_number] = image_filename
    
    cap.release()
    
    return frame_map


def convert_keypoints_to_coco_format(keypoints_data: List[Dict], 
                                     width: int, height: int) -> Tuple[List[float], int]:
    """
    Convert keypoints from custom format to COCO format.
    
    Args:
        keypoints_data: List of keypoint dictionaries from annotation
        width: Image width in pixels
        height: Image height in pixels
    
    Returns:
        Tuple of (keypoints_list, num_keypoints)
        keypoints_list: [x1, y1, v1, x2, y2, v2, x3, y3, v3]
        num_keypoints: Number of visible keypoints
    """
    # Create a dictionary for quick lookup by label
    keypoint_dict = {}
    for kp in keypoints_data:
        label = kp.get("label", "")
        if label in KEYPOINT_ORDER:
            coords = kp.get("coordinates", {}).get("point", {})
            keypoint_dict[label] = {
                "x": coords.get("x", 0.0),
                "y": coords.get("y", 0.0)
            }
    
    # Build COCO keypoint list in fixed order
    coco_keypoints = []
    num_keypoints = 0
    
    for label in KEYPOINT_ORDER:
        if label in keypoint_dict:
            # Keypoint is present
            norm_x = keypoint_dict[label]["x"]
            norm_y = keypoint_dict[label]["y"]
            
            # Convert to pixel coordinates and clamp
            pixel_x, pixel_y = normalize_to_pixel(norm_x, norm_y, width, height)
            
            coco_keypoints.extend([float(pixel_x), float(pixel_y), VISIBILITY_PRESENT])
            num_keypoints += 1
        else:
            # Keypoint is missing
            coco_keypoints.extend([0.0, 0.0, VISIBILITY_MISSING])
    
    return coco_keypoints, num_keypoints


def convert_annotation_to_coco(annotation_path: str, video_path: str, 
                               output_dir: Path, video_name: str,
                               image_width: Optional[int] = None,
                               image_height: Optional[int] = None) -> bool:
    """
    Convert annotation file to COCO format.
    
    Args:
        annotation_path: Path to annotation JSON file
        video_path: Path to video file
        output_dir: Output directory for dataset
        video_name: Name of the video file (e.g., "seq26.mp4")
        image_width: Optional image width (auto-detected if not provided)
        image_height: Optional image height (auto-detected if not provided)
    
    Returns:
        True if successful, False otherwise
    """
    print(f"\n{'='*60}")
    print(f"Converting: {video_name}")
    print(f"{'='*60}")
    
    # Load annotation JSON
    print(f"Loading annotations from: {annotation_path}")
    try:
        with open(annotation_path, 'r') as f:
            annotation_data = json.load(f)
    except Exception as e:
        print(f"Error loading annotation file: {e}")
        return False
    
    # Extract metadata
    metadata = annotation_data.get("metadata", {})
    fps = metadata.get("fps", 20)
    total_frames = metadata.get("totalFrames", 0)
    
    print(f"  Video: {video_name}")
    print(f"  FPS: {fps}")
    print(f"  Total frames: {total_frames}")
    
    # Get video dimensions
    print(f"Detecting video dimensions...")
    try:
        if image_width is None or image_height is None:
            width, height = get_video_dimensions(video_path)
            print(f"  Detected: {width}x{height}")
        else:
            width = image_width
            height = image_height
            print(f"  Using provided: {width}x{height}")
    except Exception as e:
        print(f"Error: Could not get video dimensions: {e}")
        if image_width is None or image_height is None:
            print("  Please provide --width and --height arguments")
            return False
    
    # Create output directories
    images_dir = output_dir / "images"
    annotations_dir = output_dir / "annotations"
    images_dir.mkdir(parents=True, exist_ok=True)
    annotations_dir.mkdir(parents=True, exist_ok=True)
    
    # Extract frames from video
    print(f"\nExtracting frames from video...")
    try:
        frame_map = extract_frames_from_video(video_path, images_dir, video_name)
        print(f"  Extracted {len(frame_map)} frames")
    except Exception as e:
        print(f"Error extracting frames: {e}")
        return False
    
    # Build COCO format structure
    print(f"\nBuilding COCO format annotations...")
    
    # Categories
    categories = [{
        "id": 1,
        "name": "object",
        "keypoints": KEYPOINT_ORDER,
        "skeleton": []
    }]
    
    # Images and annotations
    images = []
    annotations = []
    image_id_counter = 1
    annotation_id_counter = 1
    
    frames_data = annotation_data.get("frames", [])
    
    # Process each frame
    for frame_data in frames_data:
        frame_no = frame_data.get("frameNo", 0)
        
        # Skip if frame was not extracted
        if frame_no not in frame_map:
            warnings.warn(f"Frame {frame_no} not found in video, skipping")
            continue
        
        # Create image entry
        image_entry = {
            "id": image_id_counter,
            "file_name": frame_map[frame_no],
            "width": width,
            "height": height
        }
        images.append(image_entry)
        
        # Get annotation for this frame
        annotation_data_frame = frame_data.get("annotation", {})
        keypoints_data = annotation_data_frame.get("keypoints", [])
        
        # Convert keypoints to COCO format
        coco_keypoints, num_keypoints = convert_keypoints_to_coco_format(
            keypoints_data, width, height
        )
        
        # Create annotation entry
        annotation_entry = {
            "id": annotation_id_counter,
            "image_id": image_id_counter,
            "category_id": 1,
            "bbox": [0, 0, width, height],  # Full frame bounding box
            "num_keypoints": num_keypoints,
            "keypoints": coco_keypoints
        }
        annotations.append(annotation_entry)
        
        image_id_counter += 1
        annotation_id_counter += 1
    
    # Create final COCO JSON structure
    coco_data = {
        "info": {
            "description": f"COCO Keypoint Dataset converted from {video_name}",
            "version": "1.0"
        },
        "licenses": [],
        "categories": categories,
        "images": images,
        "annotations": annotations
    }
    
    # Save COCO JSON
    video_base = Path(video_name).stem
    coco_output_path = annotations_dir / f"{video_base}_coco.json"
    
    print(f"\nSaving COCO annotations to: {coco_output_path}")
    try:
        with open(coco_output_path, 'w') as f:
            json.dump(coco_data, f, indent=2)
        print(f"  Saved successfully")
    except Exception as e:
        print(f"Error saving COCO file: {e}")
        return False
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Conversion Summary:")
    print(f"{'='*60}")
    print(f"  Video: {video_name}")
    print(f"  Images extracted: {len(images)}")
    print(f"  Annotations created: {len(annotations)}")
    print(f"  Images directory: {images_dir}")
    print(f"  COCO JSON: {coco_output_path}")
    
    # Count frames with keypoints
    frames_with_keypoints = sum(1 for ann in annotations if ann["num_keypoints"] > 0)
    print(f"  Frames with keypoints: {frames_with_keypoints}/{len(annotations)}")
    
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Convert custom annotation format to COCO Keypoint Format"
    )
    parser.add_argument(
        '--video',
        type=str,
        required=True,
        help='Path to video file (e.g., seq26.mp4)'
    )
    parser.add_argument(
        '--annotation',
        type=str,
        required=True,
        help='Path to annotation JSON file'
    )
    parser.add_argument(
        '--output',
        type=str,
        required=True,
        help='Output directory for COCO dataset (e.g., dataset/)'
    )
    parser.add_argument(
        '--width',
        type=int,
        default=None,
        help='Image width in pixels (auto-detected from video if not provided)'
    )
    parser.add_argument(
        '--height',
        type=int,
        default=None,
        help='Image height in pixels (auto-detected from video if not provided)'
    )
    
    args = parser.parse_args()
    
    # Validate inputs
    video_path = Path(args.video)
    annotation_path = Path(args.annotation)
    output_dir = Path(args.output)
    
    if not video_path.exists():
        print(f"Error: Video file not found: {video_path}")
        return 1
    
    if not annotation_path.exists():
        print(f"Error: Annotation file not found: {annotation_path}")
        return 1
    
    # Get video name
    video_name = video_path.name
    
    # Convert to COCO format
    success = convert_annotation_to_coco(
        str(annotation_path),
        str(video_path),
        output_dir,
        video_name,
        args.width,
        args.height
    )
    
    return 0 if success else 1


if __name__ == '__main__':
    exit(main())

