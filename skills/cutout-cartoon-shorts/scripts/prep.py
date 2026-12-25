"""
Sprite measurement, trimming, and alignment tool for 2D cutout cartoons.
Outputs trimmed PNGs and exports normalized coordinate metadata to TypeScript.
"""
import os
import sys
import json
import cv2
import numpy as np

def analyze_and_trim(png_path: str, out_png_path: str, target_head_radius: float = 120.0):
    im = cv2.imread(png_path, cv2.IMREAD_UNCHANGED)
    if im is None or im.shape[2] != 4:
        raise ValueError(f"Valid 4-channel PNG required: {png_path}")

    alpha = im[:, :, 3]
    h, w = alpha.shape

    # Find alpha bounding box
    opaque_pts = np.argwhere(alpha > 15)
    if len(opaque_pts) == 0:
        raise ValueError(f"Image {png_path} is completely transparent!")

    ymin, xmin = opaque_pts.min(axis=0)
    ymax, xmax = opaque_pts.max(axis=0)

    # Pad 12 px
    pad = 12
    ymin = max(0, ymin - pad)
    xmin = max(0, xmin - pad)
    ymax = min(h, ymax + pad + 1)
    xmax = min(w, xmax + pad + 1)

    cropped = im[ymin:ymax, xmin:xmax]
    cv2.imwrite(out_png_path, cropped)

    # Analyze cropped alpha
    c_alpha = cropped[:, :, 3]
    ch, cw = c_alpha.shape
    solid = (c_alpha > 128).astype(np.uint8)

    # Inscribed circle for head (Distance Transform)
    dt = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
    hy, hx = np.unravel_index(dt.argmax(), dt.shape)
    head_radius = float(dt[hy, hx])

    # Feet base: bottom 3.5% of rows
    bottom_slice = int(ch * 0.965)
    bottom_pts = np.argwhere(solid[bottom_slice:, :] > 0)
    if len(bottom_pts) > 0:
        feet_x = float(np.median(bottom_pts[:, 1]))
        feet_y = float(ch)
    else:
        feet_x = float(cw / 2)
        feet_y = float(ch)

    scale_factor = target_head_radius / head_radius if head_radius > 0 else 1.0

    return {
        "width": cw,
        "height": ch,
        "head": {"x": int(hx), "y": int(hy), "radius": head_radius},
        "feet": {"x": int(feet_x), "y": int(feet_y)},
        "recommended_scale": round(scale_factor, 4)
    }

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python prep.py <input.png> <output.png> [target_head_radius]")
        sys.exit(1)
    rad = float(sys.argv[3]) if len(sys.argv) > 3 else 120.0
    info = analyze_and_trim(sys.argv[1], sys.argv[2], rad)
    print(json.dumps(info, indent=2))
