# lords-io-bot

A Python desktop screen-matching helper. It can match resources and UI prompts in a desktop game. It does not log into an account, call game APIs, or run as a server. Screen matching is read-only unless you explicitly enable mouse input.

## Setup

Use Python 3.10 or later and a graphical desktop supported by PyAutoGUI. On Debian or Ubuntu, use X11 and install `python3-tk` and `scrot`. On macOS you may need to grant Screen Recording and, for mouse control, Accessibility permission.

```sh
python -m venv .venv
# Activate .venv for your shell first.
python -m pip install -r requirements.txt
```

No game artwork is bundled. For a session where you have permission to automate, prepare your own reference PNGs for these UI elements at the same display scale you use for the test. Put them in the ignored `templates/` directory beside `bot.py` or specify a local directory with `--templates`.

| UI element | File |
| --- | --- |
| Coin, ore and mine control | `coin_1.png`, `ore_1.png`, `mine_menu_1.png` |
| House and unit controls | `house_1.png`, `soldier_menu_1.png` |
| Respawn and out-of-bounds prompts | `respawn.png`, `out_of_bounds.png` |
| Player appearance variants | `player_1.png`, `player_2.png`, `player_3.png` |

Run `python bot.py` to scan once without sending mouse input. The script checks the entire primary screen and cannot tell which window is active. Close unrelated windows. Only enable `--control` in a local or otherwise permitted test session. Use `--steps` to limit the run and Ctrl+C or a screen corner to stop. The current live game UI has not been tested.

## Offline tests

```sh
python -m unittest -v test_bot
```

These tests use a fake desktop and do not require screen access or send mouse input.
