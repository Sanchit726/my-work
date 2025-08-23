#!/usr/bin/env python3
"""
YOLO Frame Detection with JSON Output
Detects frames in images and generates both visual output and JSON response
with detailed frame information including row/column positions.
"""

from ultralytics import YOLO
import numpy as np
import cv2
import json
from pathlib import Path
import datetime

def calculate_iou(box1, box2):
    """Calculate Intersection over Union (IoU) of two bounding boxes"""
    x1, y1, x2, y2 = box1
    x1_b, y1_b, x2_b, y2_b = box2
    
    # Calculate intersection area
    x_left = max(x1, x1_b)
    y_top = max(y1, y1_b)
    x_right = min(x2, x2_b)
    y_bottom = min(y2, y2_b)
    
    if x_right < x_left or y_bottom < y_top:
        return 0.0
    
    intersection_area = (x_right - x_left) * (y_bottom - y_top)
    
    # Calculate union area
    area1 = (x2 - x1) * (y2 - y1)
    area2 = (x2_b - x1_b) * (y2_b - y1_b)
    union_area = area1 + area2 - intersection_area
    
    return intersection_area / union_area if union_area > 0 else 0.0

def non_max_suppression_custom(boxes, confidences, iou_threshold=0.3):
    """Apply Non-Maximum Suppression to remove overlapping boxes"""
    if len(boxes) == 0:
        return []
    
    # Convert to numpy arrays
    boxes = np.array(boxes)
    confidences = np.array(confidences)
    
    # Sort by confidence (descending)
    indices = np.argsort(confidences)[::-1]
    
    keep = []
    while len(indices) > 0:
        # Pick the box with highest confidence
        current = indices[0]
        keep.append(current)
        
        if len(indices) == 1:
            break
        
        # Calculate IoU with remaining boxes
        current_box = boxes[current]
        remaining_boxes = boxes[indices[1:]]
        
        ious = []
        for box in remaining_boxes:
            iou = calculate_iou(current_box, box)
            ious.append(iou)
        
        # Keep only boxes with IoU less than threshold
        ious = np.array(ious)
        indices = indices[1:][ious < iou_threshold]
    
    return keep

def get_position_description(center_x, center_y, img_w, img_h):
    """Get position description based on center coordinates"""
    # Divide image into 9 sections (3x3 grid)
    x_section = "Left" if center_x < img_w/3 else ("Center" if center_x < 2*img_w/3 else "Right")
    y_section = "Top" if center_y < img_h/3 else ("Middle" if center_y < 2*img_h/3 else "Bottom")
    
    if x_section == "Center" and y_section == "Middle":
        return "Center"
    else:
        return f"{y_section} {x_section}"

def process_detections_with_json(model, image_path, confidence_threshold=0.5, iou_threshold=0.3):
    """
    Process image and return both visual output and JSON data
    
    Returns:
        output_filename: Path to saved result image
        json_data: Dictionary containing detection results
    """
    # Load image
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not load image from {image_path}")
    img_h, img_w = img.shape[:2]
    
    # Run detection
    results = model(image_path, conf=confidence_threshold)
    result = results[0]
    
    # Process detections
    all_boxes = []
    all_confidences = []
    all_classes = []
    
    if result.boxes is not None and len(result.boxes) > 0:
        for i, box in enumerate(result.boxes):
            xyxy = box.xyxy[0].cpu().numpy()  # [x1, y1, x2, y2]
            conf = float(box.conf[0])
            cls = int(box.cls[0].cpu().numpy())

            # Process both frames (class 0) and undetected (class 1) with sufficient confidence
            if (cls == 0 or cls == 1) and conf >= confidence_threshold:
                # Clamp coordinates to image boundaries
                x1 = int(np.clip(xyxy[0], 0, img_w - 1))
                y1 = int(np.clip(xyxy[1], 0, img_h - 1))
                x2 = int(np.clip(xyxy[2], 0, img_w - 1))
                y2 = int(np.clip(xyxy[3], 0, img_h - 1))

                # Ensure valid bounding box (x2 > x1 and y2 > y1)
                if x2 > x1 and y2 > y1:
                    all_boxes.append([x1, y1, x2, y2])
                    all_confidences.append(conf)
                    all_classes.append(cls)
    
    # Apply NMS
    frames_detected = 0
    json_frames = []
    
    if len(all_boxes) > 0:
        keep_indices = non_max_suppression_custom(all_boxes, all_confidences, iou_threshold)
        
        # Define class names and colors
        class_names = ["Frames1", "undetected"]
        class_colors = [(0, 255, 0), (0, 0, 255)]  # Green for Frames1, Red for undetected
        
        # Sort boxes by position for grid labeling
        kept_boxes = []
        for idx in keep_indices:
            x1, y1, x2, y2 = all_boxes[idx]
            conf = all_confidences[idx]
            cls = all_classes[idx]
            center_y = (y1 + y2) // 2
            center_x = (x1 + x2) // 2
            kept_boxes.append((idx, x1, y1, x2, y2, conf, cls, center_x, center_y))
        
        # Group boxes by rows based on Y coordinate proximity
        rows = []
        current_row_boxes = []
        last_y = None
        y_threshold = 40
        
        # Sort by Y coordinate first
        kept_boxes.sort(key=lambda x: (x[8], x[7]))  # Sort by center_y, then center_x
        
        for box_data in kept_boxes:
            center_y = box_data[8]
            if last_y is None or abs(center_y - last_y) <= y_threshold:
                current_row_boxes.append(box_data)
            else:
                if current_row_boxes:
                    current_row_boxes.sort(key=lambda x: x[7])  # Sort by center_x
                    rows.append(current_row_boxes)
                current_row_boxes = [box_data]
            last_y = center_y
        
        # Add the last row
        if current_row_boxes:
            current_row_boxes.sort(key=lambda x: x[7])
            rows.append(current_row_boxes)
        
        # Draw boxes and collect JSON data
        frame_counter = 1
        for row_idx, row_boxes in enumerate(rows, 1):
            for col_idx, (idx, x1, y1, x2, y2, conf, cls, center_x, center_y) in enumerate(row_boxes, 1):
                # Get class info
                class_name = class_names[cls] if cls < len(class_names) else f"Class{cls}"
                color = class_colors[cls] if cls < len(class_colors) else (255, 255, 255)
                
                # Draw the bounding box
                cv2.rectangle(img, (x1, y1), (x2, y2), color, 3)
                
                # Create and draw grid label
                grid_label = f"r{row_idx}c{col_idx}"
                cv2.putText(img, grid_label, (x1, max(0, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
                
                # Create JSON frame data
                frame_data = {
                    "frame_name": f"Eyeglass Frame #{frame_counter}",
                    "brand_name": "Unknown",
                    "position": {
                        "description": get_position_description(center_x, center_y, img_w, img_h),
                        "coordinates": {
                            "x": int(center_x),
                            "y": int(center_y)
                        },
                        "row": row_idx,
                        "column": col_idx
                    },
                    "detection": {
                        "class": class_name,
                        "confidence": round(conf, 3),
                        "bounding_box": {
                            "x1": x1,
                            "y1": y1,
                            "x2": x2,
                            "y2": y2,
                            "width": x2 - x1,
                            "height": y2 - y1
                        }
                    },
                    "grid_id": grid_label
                }
                
                json_frames.append(frame_data)
                frames_detected += 1
                frame_counter += 1
    
    # Save result image
    image_name = Path(image_path).stem
    output_filename = f"frames_detected_{image_name}_{frames_detected}.jpg"
    cv2.imwrite(output_filename, img)
    
    # Create JSON response
    json_data = {
        "detection_summary": {
            "image_path": str(image_path),
            "image_name": image_name,
            "total_frames_detected": frames_detected,
            "frames_class_count": len([f for f in json_frames if f["detection"]["class"] == "Frames1"]),
            "undetected_class_count": len([f for f in json_frames if f["detection"]["class"] == "undetected"]),
            "detection_timestamp": datetime.datetime.now().isoformat(),
            "output_image": output_filename
        },
        "frames": json_frames
    }
    
    return output_filename, json_data

def save_json_result(json_data, image_name):
    """Save JSON data to file"""
    json_filename = f"detection_result_{image_name}.json"
    with open(json_filename, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, indent=2, ensure_ascii=False)
    return json_filename

def detect_frames_with_json(image_path, model_path, confidence_threshold=0.5, iou_threshold=0.3):
    """
    Main function to detect frames and generate JSON output
    
    Args:
        image_path: Path to input image
        model_path: Path to YOLO model weights
        confidence_threshold: Minimum confidence for detection
        iou_threshold: IoU threshold for NMS
    
    Returns:
        output_filename: Path to saved result image
        json_filename: Path to saved JSON file
        frames_detected: Number of frames detected
    """
    # Load model
    model = YOLO(model_path)
    
    # Process detections
    output_filename, json_data = process_detections_with_json(
        model, image_path, confidence_threshold, iou_threshold
    )
    
    # Save JSON result
    image_name = Path(image_path).stem
    json_filename = save_json_result(json_data, image_name)
    
    frames_detected = json_data["detection_summary"]["total_frames_detected"]
    
    return output_filename, json_filename, frames_detected

def main():
    """Main execution function"""
    # Configuration
    image_path = "IMG_5972.jpg"
    model_path = "best 1.pt"
    confidence_threshold = 0.2
    iou_threshold = 0.2

    try:
        # Process image and generate JSON
        output_filename, json_filename, frames_detected = detect_frames_with_json(
            image_path, model_path, confidence_threshold, iou_threshold
        )
        
        # Output results
        print(f"📄 Image saved as: {output_filename}")
        print(f"📋 JSON saved as: {json_filename}")
        print(f"🎯 Total frames detected: {frames_detected}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    main()
