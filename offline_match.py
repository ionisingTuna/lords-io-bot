"""Test template matching against local image files, without desktop access."""

import argparse
from pathlib import Path

from bot import CONFIDENCE


def read_pixels(path, np, image):
    try:
        with image.open(path) as source:
            return np.asarray(source.convert('RGB'))
    except (OSError, ValueError, image.DecompressionBombError) as exc:
        raise ValueError(f'Cannot read image {path}: {exc}') from exc


def find_match(frame, template, threshold, cv, np):
    """Return the centre and score of the strongest qualifying match."""
    h, w = template.shape[:2]
    if h > frame.shape[0] or w > frame.shape[1]:
        raise ValueError('Template is larger than the frame.')
    if not np.any(template != template[0, 0]):
        raise ValueError('Template is a solid colour. Include a distinctive pattern.')
    result = cv.matchTemplate(frame, template, cv.TM_CCOEFF_NORMED)
    _, score, _, (x, y) = cv.minMaxLoc(result)
    if not score > threshold:
        return None
    return x + w // 2, y + h // 2, score


def demo_images(np):
    """Generate an original fixture and an unrelated template in memory."""
    rng = np.random.default_rng(22)
    frame = rng.integers(0, 256, size=(72, 104, 3), dtype=np.uint8)
    present = frame[28:50, 43:71].copy()
    absent = rng.integers(0, 256, size=present.shape, dtype=np.uint8)
    return frame, present, absent


def describe(label, match):
    if match is None:
        return f'{label}: no match'
    x, y, score = match
    return f'{label}: matched at ({x}, {y}), score {score:.3f}'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest='task', required=True)
    tasks.add_parser('demo', help='Run a built-in match and miss on synthetic images.')
    scan = tasks.add_parser('scan', help='Compare one saved screenshot and one template.')
    scan.add_argument('frame', type=Path, help='Saved screenshot or other image file.')
    scan.add_argument('template', type=Path, help='Reference crop at the same scale.')
    args = parser.parse_args(argv)
    try:
        import cv2
        import numpy as np
        from PIL import Image
    except (ImportError, OSError) as exc:
        parser.exit(1, 'Install the offline dependencies with '
                    'python -m pip install -r requirements-offline.txt\n'
                    f'{exc}\n')

    print('Offline match only. No screen capture or mouse input.')
    if args.task == 'demo':
        frame, present, absent = demo_images(np)
        hit = find_match(frame, present, CONFIDENCE, cv2, np)
        miss = find_match(frame, absent, CONFIDENCE, cv2, np)
        print(describe('Present fixture', hit))
        print(describe('Absent fixture', miss))
        if hit is None or hit[:2] != (57, 39) or miss is not None:
            parser.exit(1, 'Demo failed: unexpected match result.\n')
        return 0

    try:
        frame = read_pixels(args.frame.expanduser(), np, Image)
        template = read_pixels(args.template.expanduser(), np, Image)
        match = find_match(frame, template, CONFIDENCE, cv2, np)
    except ValueError as exc:
        parser.error(str(exc))
    print(describe(args.template.name, match))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
