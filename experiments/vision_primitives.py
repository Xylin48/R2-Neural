"""Synthetic visual feature experiment; no camera, no model, no identity claims."""
import json
import cv2
import numpy as np


def red_regions(frame):
    if frame.dtype != np.uint8 or frame.ndim != 3 or frame.shape[2] != 3 or not frame.size:
        raise ValueError('expected nonempty uint8 BGR frame')
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (0, 160, 160), (10, 255, 255)) | cv2.inRange(hsv, (170, 160, 160), (179, 255, 255))
    count, _, stats, centers = cv2.connectedComponentsWithStats(mask)
    return [{'bbox_xywh': stats[i, :4].tolist(), 'area_px': int(stats[i, 4]),
             'centroid_xy': centers[i].tolist()} for i in range(1, count)]


def run():
    a = np.zeros((96, 128, 3), np.uint8)
    b = a.copy()
    a[30:50, 20:40] = (0, 0, 255)
    b[30:50, 32:52] = (0, 0, 255)
    first, second = red_regions(a), red_regions(b)
    assert first == [{'bbox_xywh': [20, 30, 20, 20], 'area_px': 400, 'centroid_xy': [29.5, 39.5]}]
    assert second == [{'bbox_xywh': [32, 30, 20, 20], 'area_px': 400, 'centroid_xy': [41.5, 39.5]}]
    changed = int(np.count_nonzero(cv2.absdiff(a, b).max(2)))
    assert changed == 480
    assert red_regions(np.zeros_like(a)) == []
    green = np.zeros_like(a)
    green[30:50, 20:40] = (0, 255, 0)
    assert red_regions(green) == []
    try:
        red_regions(np.zeros((96, 128), np.uint8))
    except ValueError:
        pass
    else:
        raise AssertionError('invalid frame accepted')
    result = {'fixture': 'synthetic translated red rectangle', 'opencv': cv2.__version__,
              'numpy': np.__version__, 'first_regions': first, 'second_regions': second,
              'changed_pixels': changed, 'centroid_delta_xy': [12.0, 0.0],
              'limitations': 'Color threshold and connected components only; no object identity or motion tracking.'}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    run()
