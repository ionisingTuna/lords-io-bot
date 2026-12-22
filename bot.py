"""Desktop screen matching for the original Lordzio game helper."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
import sys
import time
from typing import Literal, Protocol


ASSETS = Path(__file__).resolve().with_name("templates")
CONFIDENCE = 0.7
PLAYER_TEMPLATES = ('player_1.png', 'player_2.png', 'player_3.png')
REQUIRED_TEMPLATES = (*PLAYER_TEMPLATES, 'respawn.png', 'out_of_bounds.png',
                      'ore_1.png', 'mine_menu_1.png', 'coin_1.png', 'house_1.png',
                      'soldier_menu_1.png')


Point = tuple[int, int]
MouseButton = Literal['left', 'right', 'middle']


class DesktopGUI(Protocol):
    @property
    def ImageNotFoundException(self) -> type[Exception]: ...

    def locateCenterOnScreen(self, path: str, /, *, confidence: float) -> Point | None: ...

    def onScreen(self, x: int, y: int, /) -> bool: ...

    def moveTo(self, x: int, y: int, /) -> None: ...

    def click(self, *, button: MouseButton, clicks: int) -> None: ...


class Desktop:
    def __init__(self, gui: DesktopGUI, control: bool = False, templates: Path = ASSETS) -> None:
        self.gui = gui
        self.control = control
        self.templates = templates

    def locate(self, template: str) -> Point | None:
        try:
            point = self.gui.locateCenterOnScreen(
                str(self.templates / template), confidence=CONFIDENCE
            )
        except self.gui.ImageNotFoundException:
            point = None
        if not self.control and point is not None:
            print(f'Matched {template} at {tuple(point)}.')
        return point

    def move(self, point: Point | None) -> bool:
        if point is None or not self.gui.onScreen(*point):
            return False
        if self.control:
            self.gui.moveTo(*point)
        return True

    def click(self, *, button: MouseButton = 'left', clicks: int = 1) -> None:
        if self.control:
            self.gui.click(button=button, clicks=clicks)

    def click_at(
        self, point: Point | None, *, button: MouseButton = 'left', clicks: int = 1
    ) -> bool:
        if self.move(point):
            self.click(button=button, clicks=clicks)
            return True
        return False


class Bot:
    def __init__(self, desktop: Desktop) -> None:
        self.desktop = desktop
        self.iteration = 0
        self.last_heading: Point | None = None

    def step(self) -> None:
        self.iteration += 1
        desktop = self.desktop
        desktop.click_at(desktop.locate('respawn.png'))
        if desktop.locate('out_of_bounds.png') is not None:
            player = None
            for template in PLAYER_TEMPLATES:
                player = desktop.locate(template)
                if player is not None:
                    break
            if player is not None:
                x, y = player
                target_x, target_y = self.last_heading or (500, 500)
                desktop.move((x - target_x // 2, y - target_y // 2))
                self.last_heading = None

        ore = desktop.locate('ore_1.png')
        if ore is not None and desktop.click_at(desktop.locate('mine_menu_1.png')):
            # Opening the menu can change what's visible. Never click the old point.
            ore = desktop.locate('ore_1.png')
            if desktop.click_at(ore):
                self.last_heading = ore
            return

        coin = desktop.locate('coin_1.png')
        coin_visible = desktop.move(coin)
        if coin_visible:
            self.last_heading = coin
            if self.iteration % 10 == 0 and desktop.click_at(desktop.locate('house_1.png')):
                desktop.click_at(coin)
        if self.iteration % 5 == 0:
            desktop.click_at(desktop.locate('soldier_menu_1.png'), clicks=10)
        if coin_visible and self.iteration % 6 == 0:
            desktop.click_at(coin, button='right')


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control', action='store_true', help='Allow real mouse input.')
    parser.add_argument('--steps', type=int, help='Stop after this many iterations.')
    parser.add_argument('--templates', type=Path, default=ASSETS,
                        help='Directory containing your own template PNGs.')
    args = parser.parse_args(argv)
    if args.steps is not None and args.steps < 1:
        parser.error('--steps must be at least 1')
    template_path: Path = args.templates
    templates = template_path.expanduser().resolve()
    missing = [name for name in REQUIRED_TEMPLATES if not (templates / name).is_file()]
    if missing:
        parser.error('missing template images: ' + ', '.join(missing) +
                     '. See the README and pass --templates for a different directory.')
    if sys.platform.startswith('linux'):
        try:
            import tkinter  # Required by PyAutoGUI's MouseInfo dependency on Linux.
        except ImportError:
            parser.exit(1, 'Install Tk for Python (python3-tk on Debian or Ubuntu).\n')
    try:
        import pyautogui
    except ImportError:
        parser.exit(1, 'Install the desktop dependencies: python -m pip install -r requirements.txt\n')
    except (KeyError, OSError) as exc:
        parser.exit(1, f'PyAutoGUI needs a supported graphical desktop: {exc}\n')

    pyautogui.FAILSAFE = True
    requested_steps: int | None = args.steps
    steps = requested_steps if requested_steps is not None else (None if args.control else 1)
    bot = Bot(Desktop(pyautogui, control=args.control, templates=templates))
    if args.control:
        print('Mouse control starts in 3 seconds. Ctrl+C or a screen corner stops it.', flush=True)
    else:
        print('Screen matching only. No mouse input is sent.')
    try:
        if args.control:
            time.sleep(3)
        while steps is None or bot.iteration < steps:
            bot.step()
            if steps is None or bot.iteration < steps:
                time.sleep(0.1)
    except (KeyboardInterrupt, pyautogui.FailSafeException):
        print('Stopped.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
