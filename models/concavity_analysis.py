"""
concavity_analysis.py
=====================
Inferior-border concavity depth for CV2, CV3 and CV4.

Method (one function per step so each can be checked on its own):

    1. find_inferior_border()   -> trace the inferior border of the vertebra
       find_endpoints()         -> the two endpoints of that border
    2. (reference line)         -> straight line between the two endpoints
    3. + 4. perpendicular_depth() -> deepest point of the concavity and its
                                     perpendicular distance to the reference line

The detector (best_detect.pt) only gives bounding boxes, not masks, so the
border is recovered from image intensity inside each box. Everything that can
be tuned lives in the "TUNABLE SETTINGS" block below.

Typical use (inside the AI pipeline, after YOLO detection):

    from concavity_analysis import run_concavity_analysis
    results, overlay = run_concavity_analysis(detection_results[0])
    ai_result["concavity_results"] = results
    ai_result["concavity_overlay"] = overlay      # BGR image, shown by result.py

Troubleshooting from the command line:

    python concavity_analysis.py xray.jpg --weights best_detect.pt --out debug/
"""

from __future__ import annotations

import math

"""
CVM lower-border concavity analysis (C2, C3, C4)
on lateral cephalometric radiographs.

Manual landmark selection:
lp = Most posterior point of the lower border
lm = Deepest point of the lower-border concavity
la = Most anterior point of the lower border

Concavity depth = perpendicular distance from lm to lp-la line.
Concavity is PRESENT if depth >= 1 mm.

Run: streamlit run cvm_concavity_app.py
"""

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter

VERTEBRAE = ("CV2", "CV3", "CV4")

# ============================================================
# TUNABLE SETTINGS
# ============================================================

# Where to look for the inferior border inside the (padded) box.
# 0.45 = only search the lower 55 % of the box.
SEARCH_TOP_FRAC = 0.45
# The YOLO box can be slightly tight, so extend it downwards by this fraction.
BOTTOM_PAD_FRAC = 0.10
# Ignore this fraction of columns at each side (rounded corners, no clear border).
SIDE_MARGIN_FRAC = 0.05
# Each endpoint is the lowest point of the border inside this outer fraction.
ENDPOINT_ZONE_FRAC = 0.25

# Border tracing: max vertical jump between neighbouring columns, and how
# strongly jumps are penalised (higher = smoother, stiffer border).
MAX_STEP_PX = 2
SMOOTHNESS_PENALTY = 0.05

# Classification uses depth / chord length, so it does not depend on image size.
# !! PLACEHOLDER VALUES - not clinically validated. Tune them against your own
# !! labelled CVM images (see the notes delivered with this file).
FLAT_MAX_RATIO = 0.03       # below this  -> "Flat"
MODERATE_MAX_RATIO = 0.07   # below this  -> "Moderate", otherwise "Deep"

# Warnings (the result is still returned, but flagged).
MIN_EDGE_QUALITY = 0.25     # mean normalised edge strength along the border
MIN_CHORD_FRAC = 0.40       # endpoints must span at least this much of the box width


# ============================================================
# SMALL HELPERS
# ============================================================

def _to_numpy(x):
    """torch tensor / list / ndarray -> ndarray."""
    if hasattr(x, "cpu"):
        x = x.cpu()
    if hasattr(x, "numpy"):
        x = x.numpy()
    return np.asarray(x)


def classify_concavity(depth_ratio):
    if depth_ratio is None:
        return "Unable to Analyse"
    if depth_ratio < FLAT_MAX_RATIO:
        return "Flat"
    if depth_ratio < MODERATE_MAX_RATIO:
        return "Moderate"
    return "Deep"


def _failed(vertebra, reason):
    return {
        "vertebra": vertebra,
        "depth_px": None,
        "depth_ratio": None,
        "classification": "Unable to Analyse",
        "warning": reason,
    }


def calculate_morphological_measurements(measurement):
    """Calculate box/border-derived image measurements in pixels."""
    if measurement.get("depth_px") is None:
        return None

    x1, y1, x2, y2 = measurement["box"]
    border = measurement.get("border")
    if border is None:
        return {"AH": None, "PH": None, "MH": None, "W": round(float(x2 - x1), 2)}

    border_x = border[:, 0]
    border_y = border[:, 1]

    def height_at(frac):
        target_x = x1 + (x2 - x1) * frac
        index = int(np.argmin(np.abs(border_x - target_x)))
        return round(float(border_y[index] - y1), 2)

    return {
        "AH": height_at(0.25),
        "MH": height_at(0.50),
        "PH": height_at(0.75),
        "W": round(float(x2 - x1), 2),
    }


# ============================================================
# STEP 1a: TRACE THE INFERIOR BORDER
# ============================================================

def find_inferior_border(gray, search_top_frac=SEARCH_TOP_FRAC):
    """
    Trace the inferior border of the vertebra inside a grayscale crop.

    The inferior border is where bright bone turns into the darker disc space
    when moving DOWN the image, i.e. a strong negative vertical gradient.
    For every column we need one y value; picking the strongest edge per column
    is noisy, so a small dynamic-programming pass picks the strongest *connected*
    path left to right (neighbouring columns may differ by at most MAX_STEP_PX).

    Returns
    -------
    xs, ys : float arrays (crop coordinates), one point per column
    quality : float 0..1, mean normalised edge strength along the border
    debug : dict with the intermediate images (for troubleshooting)
    """
    h, w = gray.shape
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4))
    g = clahe.apply(gray)
    sigma = max(1.5, 0.012 * w)
    blur = cv2.GaussianBlur(g, (0, 0), sigma)
    gy = cv2.Sobel(blur, cv2.CV_32F, 0, 1, ksize=3)

    y0 = int(search_top_frac * h)
    x0 = int(SIDE_MARGIN_FRAC * w)
    x1 = w - x0
    edge = np.clip(-gy, 0, None)[y0:, x0:x1]       # dark BELOW bright
    scale = np.percentile(edge, 99)
    if scale <= 1e-6:
        return None, None, 0.0, {"gray": gray, "edge": edge, "window": (x0, y0, x1, h)}
    edge = np.clip(edge / scale, 0, 1)

    H, W = edge.shape
    K = MAX_STEP_PX
    best = np.zeros((H, W), np.float32)
    back = np.zeros((H, W), np.int32)
    best[:, 0] = edge[:, 0]
    rows = np.arange(H)
    for x in range(1, W):
        cands = np.full((2 * K + 1, H), -np.inf, np.float32)
        for i, d in enumerate(range(-K, K + 1)):
            src = rows + d
            ok = (src >= 0) & (src < H)
            cands[i, ok] = best[src[ok], x - 1] - SMOOTHNESS_PENALTY * abs(d)
        arg = cands.argmax(axis=0)
        best[:, x] = edge[:, x] + cands[arg, rows]
        back[:, x] = rows + (arg - K)

    path = np.zeros(W, np.int32)
    path[-1] = int(best[:, -1].argmax())
    for x in range(W - 1, 0, -1):
        path[x - 1] = back[path[x], x]

    quality = float(edge[path, np.arange(W)].mean())

    # light smoothing of the traced border
    ys = median_filter(path.astype(np.float32), size=5, mode="nearest")
    ys = gaussian_filter1d(ys, sigma=max(2.0, 0.03 * W), mode="nearest")
    xs = np.arange(W, dtype=np.float32) + x0
    ys = ys + y0

    debug = {"gray": gray, "edge": edge, "window": (x0, y0, x1, h)}
    return xs, ys, quality, debug


# ============================================================
# STEP 1b: THE TWO ENDPOINTS
# ============================================================

def find_endpoints(ys, zone_frac=ENDPOINT_ZONE_FRAC):
    """
    Endpoints of the inferior border = the two lowest points (largest y) in the
    outer parts of the border. Between them the border rises into the body of
    the vertebra if a concavity is present.
    Returns (left_index, right_index).
    """
    n = len(ys)
    z = max(3, int(zone_frac * n))
    ia = int(np.argmax(ys[:z]))
    ib = n - z + int(np.argmax(ys[n - z:]))
    return ia, ib


# ============================================================
# STEPS 2-4: REFERENCE LINE, DEEPEST POINT, PERPENDICULAR DEPTH
# ============================================================

def perpendicular_depth(xs, ys, ia, ib):
    """
    Reference line = straight line from border point `ia` to border point `ib`.
    For every border point between them, compute its perpendicular distance to
    that line, counted positive when the point lies on the superior side
    (towards the inside of the vertebral body, i.e. a concavity).

    Returns
    -------
    depth : float  (0.0 when the border bulges outwards / is flat)
    k : int        index of the deepest point
    foot : (x, y)  point on the reference line directly "below" the deepest point
    chord : float  length of the reference line
    """
    ax, ay, bx, by = xs[ia], ys[ia], xs[ib], ys[ib]
    dx, dy = bx - ax, by - ay
    chord = math.hypot(dx, dy)
    if chord < 1e-6:
        raise ValueError("endpoints coincide")

    # unit normal, chosen so that it points UP in the image (towards the body)
    nx, ny = dy / chord, -dx / chord
    if ny > 0:
        nx, ny = -nx, -ny

    seg = slice(ia, ib + 1)
    signed = (xs[seg] - ax) * nx + (ys[seg] - ay) * ny
    j = int(np.argmax(signed))
    depth = float(signed[j])
    k = ia + j
    foot = (float(xs[k] - depth * nx), float(ys[k] - depth * ny))
    return max(depth, 0.0), k, foot, chord


# ============================================================
# ONE VERTEBRA
# ============================================================

def estimate_concavity(crop, vertebra="CV?", offset=(0, 0), debug=False):
    """
    Measure the inferior concavity of one vertebra from its image crop.

    crop    : BGR or grayscale image of the vertebra (the YOLO box, see
              analyse_detections for padding)
    offset  : (x, y) of the crop's top-left corner in the full image; all
              returned coordinates are in full-image pixels.
    """
    if crop is None or crop.size == 0:
        return _failed(vertebra, "empty crop")
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    h, w = gray.shape
    if w < 24 or h < 24:
        return _failed(vertebra, "crop too small")

    xs, ys, quality, dbg = find_inferior_border(gray)
    if xs is None:
        return _failed(vertebra, "no edge found in crop")

    ia, ib = find_endpoints(ys)
    if ib - ia < 3:
        return _failed(vertebra, "could not locate two distinct endpoints")

    depth, k, foot, chord = perpendicular_depth(xs, ys, ia, ib)

    warnings = []
    if quality < MIN_EDGE_QUALITY:
        warnings.append("weak edge contrast - border may be unreliable")
    if chord < MIN_CHORD_FRAC * w:
        warnings.append("endpoints span a small part of the box")

    ox, oy = offset
    ratio = depth / chord
    result = {
        "vertebra": vertebra,
        "depth_px": round(depth, 2),
        "depth_ratio": round(ratio, 4),
        "classification": classify_concavity(ratio),
        "chord_px": round(chord, 2),
        "endpoints": [(float(xs[ia] + ox), float(ys[ia] + oy)),
                      (float(xs[ib] + ox), float(ys[ib] + oy))],
        "deepest_point": (float(xs[k] + ox), float(ys[k] + oy)),
        "foot_point": (foot[0] + ox, foot[1] + oy),
        "border": np.stack([xs + ox, ys + oy], axis=1),
        "edge_quality": round(quality, 3),
        "warning": "; ".join(warnings) if warnings else None,
    }
    if debug:
        result["_debug"] = dbg
    return result


# ============================================================
# ALL VERTEBRAE FROM THE YOLO RESULT
# ============================================================

def analyse_detections(detection_result, debug=False):
    """
    detection_result : one ultralytics Results object (i.e. detection_results[0]).
    Returns a list with one dict per vertebra in VERTEBRAE order. A vertebra that
    was not detected gets a 'Unable to Analyse' entry, so result.py always has
    three rows to show.
    """
    img = detection_result.orig_img                      # BGR
    names = detection_result.names
    boxes = detection_result.boxes
    xyxy = _to_numpy(boxes.xyxy)
    cls = _to_numpy(boxes.cls).astype(int)
    conf = _to_numpy(boxes.conf)

    best = {}                                            # highest-confidence box per vertebra
    for box, c, p in zip(xyxy, cls, conf):
        name = str(names[int(c)]).upper()
        if name in VERTEBRAE and (name not in best or p > best[name][1]):
            best[name] = (box, p)

    H, W = img.shape[:2]
    results = []
    for name in VERTEBRAE:
        if name not in best:
            results.append(_failed(name, "vertebra not detected"))
            continue
        x1, y1, x2, y2 = best[name][0]
        pad = int(round(BOTTOM_PAD_FRAC * (y2 - y1)))
        x1, y1 = max(0, int(x1)), max(0, int(y1))
        x2, y2 = min(W, int(x2)), min(H, int(y2) + pad)
        res = estimate_concavity(img[y1:y2, x1:x2], vertebra=name,
                                 offset=(x1, y1), debug=debug)
        res["box"] = (x1, y1, x2, y2)
        results.append(res)
    return results


# ============================================================
# OVERLAY FOR THE RESULT PAGE
# ============================================================

def draw_concavity_overlay(image_bgr, results, crop_margin=0.12):
    """
    Draw border (green), reference line (yellow), endpoints (blue), deepest
    point (red) and the perpendicular depth segment (red) for every vertebra.
    The image is cropped around the analysed vertebrae so it is readable on screen.
    """
    out = image_bgr.copy()
    H, W = out.shape[:2]
    ok = [r for r in results if r.get("depth_px") is not None]
    if not ok:
        return out

    boxes = np.array([r["box"] for r in ok])
    bx1, by1 = boxes[:, 0].min(), boxes[:, 1].min()
    bx2, by2 = boxes[:, 2].max(), boxes[:, 3].max()
    mx, my = int((bx2 - bx1) * crop_margin), int((by2 - by1) * crop_margin)
    cx1, cy1 = max(0, bx1 - mx), max(0, by1 - my)
    cx2, cy2 = min(W, bx2 + mx), min(H, by2 + my)

    t = max(1, int(round(min(cx2 - cx1, cy2 - cy1) / 250)))
    pt = lambda p: (int(round(p[0])), int(round(p[1])))

    for r in ok:
        cv2.polylines(out, [r["border"].round().astype(np.int32).reshape(-1, 1, 2)],
                      False, (0, 200, 0), t, cv2.LINE_AA)
        a, b = r["endpoints"]
        cv2.line(out, pt(a), pt(b), (0, 220, 255), t, cv2.LINE_AA)
        cv2.line(out, pt(r["foot_point"]), pt(r["deepest_point"]), (0, 0, 255), t, cv2.LINE_AA)
        for e in (a, b):
            cv2.circle(out, pt(e), 2 * t + 1, (255, 100, 0), -1, cv2.LINE_AA)
        cv2.circle(out, pt(r["deepest_point"]), 2 * t + 1, (0, 0, 255), -1, cv2.LINE_AA)
        label = f'{r["vertebra"]} {r["depth_px"]:.1f}px'
        cv2.putText(out, label, (int(r["box"][0]), max(12, int(r["box"][1]) - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35 * t + 0.25, (255, 255, 255), t + 1, cv2.LINE_AA)
        cv2.putText(out, label, (int(r["box"][0]), max(12, int(r["box"][1]) - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35 * t + 0.25, (0, 0, 0), t, cv2.LINE_AA)

    return out[cy1:cy2, cx1:cx2]


# ============================================================
# ENTRY POINT USED BY THE PIPELINE
# ============================================================

def run_concavity_analysis(detection_result, debug=False):
    """Returns (results, overlay_bgr). Store both in ai_result for result.py."""
    results = analyse_detections(detection_result, debug=debug)
    overlay = draw_concavity_overlay(detection_result.orig_img, results)
    return results, overlay


# ============================================================
# COMMAND-LINE TROUBLESHOOTING
# ============================================================

def draw_concavity_debug_panel(res, image_bgr):
    """Show a contextual vertebra crop with its traced border and landmarks."""
    image_height, image_width = image_bgr.shape[:2]
    box_x1, box_y1, box_x2, box_y2 = res["box"]
    box_width, box_height = box_x2 - box_x1, box_y2 - box_y1
    margin_x = int(round(box_width * 0.75))
    margin_y = int(round(box_height * 0.75))
    crop_x1 = max(0, box_x1 - margin_x)
    crop_y1 = max(0, box_y1 - margin_y)
    crop_x2 = min(image_width, box_x2 + margin_x)
    crop_y2 = min(image_height, box_y2 + margin_y)
    crop_origin = np.array([crop_x1, crop_y1])

    gray = cv2.cvtColor(image_bgr[crop_y1:crop_y2, crop_x1:crop_x2], cv2.COLOR_BGR2GRAY)
    gray = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    local_box = (box_x1 - crop_x1, box_y1 - crop_y1,
                 box_x2 - crop_x1, box_y2 - crop_y1)
    cv2.rectangle(gray, local_box[:2], local_box[2:], (255, 160, 0), 1)

    if res.get("depth_px") is None or "_debug" not in res:
        return cv2.resize(gray, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)

    border = res["border"] - crop_origin
    cv2.polylines(gray, [border.round().astype(np.int32).reshape(-1, 1, 2)],
                  False, (0, 200, 0), 1)
    endpoints = np.asarray(res["endpoints"]) - crop_origin
    endpoint_a, endpoint_b = endpoints.round().astype(np.int32)
    cv2.line(gray, tuple(endpoint_a), tuple(endpoint_b), (0, 220, 255), 1)
    deepest = tuple((np.asarray(res["deepest_point"]) - crop_origin).round().astype(np.int32))
    foot = tuple((np.asarray(res["foot_point"]) - crop_origin).round().astype(np.int32))
    cv2.line(gray, foot, deepest, (0, 0, 255), 1)
    cv2.circle(gray, tuple(endpoint_a), 2, (255, 100, 0), -1)
    cv2.circle(gray, tuple(endpoint_b), 2, (255, 100, 0), -1)
    cv2.circle(gray, deepest, 2, (0, 0, 255), -1)

    scale = min(4, 1600 / max(gray.shape[:2]))
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    return cv2.resize(gray, None, fx=scale, fy=scale, interpolation=interpolation)


if __name__ == "__main__":
    import argparse
    import os
    from ultralytics import YOLO

    ap = argparse.ArgumentParser(description="Run detection + concavity analysis on one image")
    ap.add_argument("image")
    ap.add_argument("--weights", default="best_detect.pt")
    ap.add_argument("--out", default="concavity_debug")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    det = YOLO(args.weights)(args.image)[0]
    results = analyse_detections(det, debug=True)
    cv2.imwrite(os.path.join(args.out, "overlay.png"),
                draw_concavity_overlay(det.orig_img, results))

    for r in results:
        line = f'{r["vertebra"]}: '
        if r["depth_px"] is None:
            line += f'unable to analyse ({r["warning"]})'
        else:
            line += (f'depth {r["depth_px"]:.2f}px  ratio {r["depth_ratio"]:.3f}  '
                     f'{r["classification"]}  edge_quality {r["edge_quality"]}')
            if r["warning"]:
                line += f'  [!] {r["warning"]}'
            cv2.imwrite(os.path.join(args.out, f'{r["vertebra"]}_debug.png'),
                        draw_concavity_debug_panel(r, det.orig_img))
        print(line)
    print(f"debug images saved in {args.out}/")
