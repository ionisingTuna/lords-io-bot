"""Test template matching against local image files, without desktop access."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, cast

from bot import CONFIDENCE


if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray
    from PIL.Image import Image

    Pixels = NDArray[np.uint8]
    Scores = NDArray[np.float32]

Match = tuple[int, int, float]


class RandomPixels(Protocol):
    def integers(
        self, low: int, high: int, /, *, size: tuple[int, ...], dtype: type[np.uint8]
    ) -> Pixels: ...


class RandomSource(Protocol):
    def default_rng(self, seed: int, /) -> RandomPixels: ...


class ArrayOps(Protocol):
    @property
    def uint8(self) -> type[np.uint8]: ...

    @property
    def random(self) -> RandomSource: ...

    def asarray(self, image: Image, /) -> Pixels: ...

    def any(self, array: NDArray[np.bool_], /) -> bool | np.bool_: ...


class ImageLoader(Protocol):
    @property
    def DecompressionBombError(self) -> type[Exception]: ...

    def open(self, path: Path, /) -> Image: ...


class TemplateOps(Protocol):
    @property
    def TM_CCOEFF_NORMED(self) -> int: ...

    def matchTemplate(self, frame: Pixels, template: Pixels, method: int, /) -> Scores: ...

    def minMaxLoc(
        self, scores: Scores, /
    ) -> tuple[float, float, tuple[int, int], tuple[int, int]]: ...


def read_pixels(path: Path, np: ArrayOps, image: ImageLoader) -> Pixels:
    try:
        with image.open(path) as source:
            return np.asarray(source.convert('RGB'))
    except (OSError, ValueError, image.DecompressionBombError) as exc:
        raise ValueError(f'Cannot read image {path}: {exc}') from exc


def find_match(
    frame: Pixels, template: Pixels, threshold: float, cv: TemplateOps, np: ArrayOps
) -> Match | None:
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


def demo_images(np: ArrayOps) -> tuple[Pixels, Pixels, Pixels]:
    """Generate an original fixture and an unrelated template in memory."""
    rng = np.random.default_rng(22)
    frame = rng.integers(0, 256, size=(72, 104, 3), dtype=np.uint8)
    present = frame[28:50, 43:71].copy()
    absent = rng.integers(0, 256, size=present.shape, dtype=np.uint8)
    return frame, present, absent


def describe(label: str, match: Match | None) -> str:
    if match is None:
        return f'{label}: no match'
    x, y, score = match
    return f'{label}: matched at ({x}, {y}), score {score:.3f}'


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest='task', required=True)
    tasks.add_parser('demo', help='Run a built-in match and miss on synthetic images.')
    scan = tasks.add_parser('scan', help='Compare one saved screenshot and one template.')
    scan.add_argument('frame', type=Path, help='Saved screenshot or other image file.')
    scan.add_argument('template', type=Path, help='Reference crop at the same scale.')
    args = parser.parse_args(argv)
    try:
        import cv2
        import numpy
        from PIL import Image as image_loader
    except (ImportError, OSError) as exc:
        parser.exit(1, 'Install the offline dependencies with '
                    'python -m pip install -r requirements-offline.txt\n'
                    f'{exc}\n')

    # Third-party APIs expose broader types than the RGB-only operations used here.
    arrays = cast(ArrayOps, numpy)
    matcher = cast(TemplateOps, cv2)
    print('Offline match only. No screen capture or mouse input.')
    if args.task == 'demo':
        frame, present, absent = demo_images(arrays)
        hit = find_match(frame, present, CONFIDENCE, matcher, arrays)
        miss = find_match(frame, absent, CONFIDENCE, matcher, arrays)
        print(describe('Present fixture', hit))
        print(describe('Absent fixture', miss))
        if hit is None or hit[:2] != (57, 39) or miss is not None:
            parser.exit(1, 'Demo failed: unexpected match result.\n')
        return 0

    frame_path: Path = args.frame
    template_path: Path = args.template
    try:
        frame = read_pixels(frame_path.expanduser(), arrays, image_loader)
        template = read_pixels(template_path.expanduser(), arrays, image_loader)
        match = find_match(frame, template, CONFIDENCE, matcher, arrays)
    except ValueError as exc:
        parser.error(str(exc))
    print(describe(template_path.name, match))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
