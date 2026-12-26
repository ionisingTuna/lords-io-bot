# lords-io-bot

https://github.com/user-attachments/assets/3858f438-0773-4040-97ec-c1a5d871a933

[Watch the 8 second promo](promo/promo.mp4)

![Synthetic screenshot of the lords-io-bot offline demo output](screenshots/offline-demo.png)

![Synthetic diagram of lords-io-bot template matching with fictional shapes](screenshots/template-scan.png)

A Python template-matching helper for the original Lordzio project. Start with the offline demo: it checks whether a reference crop appears in an image. It needs no game, account, artwork, graphical desktop or mouse access.

## Try it offline

Use Python 3.10 or later and run these commands from the repository directory:

```sh
python -m venv .venv
```

Activate the environment (`source .venv/bin/activate` on bash/zsh, or `.venv\Scripts\Activate.ps1` in PowerShell), then run:

```sh
python -m pip install -r requirements-offline.txt
python offline_match.py demo
```

The demo prints `Present fixture: matched at (57, 39), score 1.000` and `Absent fixture: no match`. It generates both images locally and does not capture your screen.

To check an image you already saved:

```sh
python offline_match.py scan screenshot.png "reference crop.png"
```

Use an opaque, distinctive crop at the same pixel scale as the screenshot. Do not resize either image between capture and comparison. The coordinates are the centre of the best match in screenshot pixels. `no match` is a valid result; missing, unreadable, oversized or solid-colour templates give an error. The matcher does not handle scale changes or rotation. Keep personal screenshots and templates out of the repository.

## Verify your own crops offline

Use PNG screenshots you captured manually at the same browser zoom and display
scale. Pick three different frames: one to crop from, one in which the same
target is visible, and one with similar scenery but no target. This avoids
mistaking a match against its source image for reliable detection.

```sh
python calibrate.py crop capture.png coin_1.png 100 80 24 20
python calibrate.py check coin_1.png --present 272,136=coin-visible.png --absent no-coin.png
```

Replace the example coordinates with your crop rectangle and the expected centre
in the check screenshot. Add more `--present X,Y=FILE` and `--absent FILE` cases
for different backgrounds. `check` prints the best score and centre for each
frame, and exits nonzero if it misses the expected centre or detects a false
positive. Keep screenshots and artwork local. These commands never open a game,
capture a screen or send input. Template matching does not resize or rotate crops.

The official browser game displayed its hero screen during verification, but a
playable session and the current gameplay artwork were not confirmed. Do not use
the legacy mouse helper against a public multiplayer match.

## Run the tests

```sh
python -m unittest discover -v
python -m pip install -r requirements-dev.txt
python -m mypy
```

The offline CLI tests use generated images. The desktop tests use a fake input device. Neither needs a graphical session, accesses the game, or moves the mouse. CI runs both checks on Python 3.10 and 3.14.

## Optional desktop check

The legacy desktop helper checks the entire primary screen and does not know which window is active. Desktop capture depends on the OS and display configuration. Testing the offline demo does not validate screen permissions, display scaling or the current game's artwork.

Install the desktop extras with `python -m pip install -r requirements.txt`. On Debian or Ubuntu use X11 and install `python3-tk` and `scrot`. On macOS, grant Screen Recording access if requested. No game artwork is bundled. For a local test you control, use your own template crops from the same display scale. The `templates/` folder next to `bot.py` is ignored by Git.

| UI element | File |
| --- | --- |
| Coin, ore and mine control | `coin_1.png`, `ore_1.png`, `mine_menu_1.png` |
| House and unit controls | `house_1.png`, `soldier_menu_1.png` |
| Respawn and out-of-bounds prompts | `respawn.png`, `out_of_bounds.png` |
| Player appearance variants | `player_1.png`, `player_2.png`, `player_3.png` |

First check your crops with `offline_match.py scan` against a saved screenshot. If that works, use `python bot.py --steps 1 --templates templates` with just your local test window on the primary screen. This scans once and does not move or click the mouse. Keep mouse control off for verification. Real game compatibility is not verified.

## License

The repository code and docs are [MIT-licensed](LICENSE). Game artwork is not included.

## Architecture

```mermaid
flowchart TD
    A["Offline: generated demo or saved image and crop"] --> B["offline_match.py: compare the template with the image"]
    B --> C["Report the detection result"]
    D["Optional desktop integration in bot.py"] --> E["Read a local screen image and inspect templates"]
    F["Tests: generated images and fake input device"] --> B
    F --> E
```

## Local setup

```mermaid
flowchart TD
    A["Python 3.10 or newer in a virtual environment"] --> B["Install requirements-offline.txt"]
    B --> C["python offline_match.py demo"]
    B --> D["Install development requirements for all checks"]
    D --> E["python -m unittest discover -v and python -m mypy"]
```
