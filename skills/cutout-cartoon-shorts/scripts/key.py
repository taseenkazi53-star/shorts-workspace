"""
Keying and alpha cleanup utility for cutout cartoon sprites.
Removes solid backdrop color connected to the borders and preserves clean outlines.
"""
import sys
import cv2
import numpy as np

def clean_key(image_path: str, output_path: str, tolerance: int = 50):
    im = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
    if im is None:
        print(f"Error: Could not read image {image_path}")
        return False

    h, w = im.shape[:2]
    # Sample border pixels to detect dominant background color
    borders = np.concatenate([im[0, :], im[-1, :], im[:, 0], im[:, -1]], axis=0)
    bg_color = np.median(borders[:, :3], axis=0)

    # Compute Euclidean distance from the background color
    bgr = im[:, :, :3].astype(np.float32)
    dist = np.sqrt(np.sum((bgr - bg_color) ** 2, axis=2))

    # Binary background mask
    near_bg = (dist < tolerance).astype(np.uint8)

    # Flood fill from outside border to avoid removing internal matching colors
    flood = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(near_bg, flood, (0, 0), 2)
    outer_bg = (near_bg == 2)

    # Create new alpha channel
    if im.shape[2] == 4:
        alpha = im[:, :, 3].copy()
    else:
        alpha = np.full((h, w), 255, dtype=np.uint8)

    alpha[outer_bg] = 0

    # Ensure 4-channel output
    if im.shape[2] == 3:
        im = np.dstack([im, alpha])
    else:
        im[:, :, 3] = alpha

    cv2.imwrite(output_path, im)
    print(f"Keyed image saved to {output_path}")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python key.py <input.png> <output.png> [tolerance]")
        sys.exit(1)
    tol = int(sys.argv[3]) if len(sys.argv) > 3 else 50
    clean_key(sys.argv[1], sys.argv[2], tol)
