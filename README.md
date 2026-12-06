# agy-hud

A lightweight, zero-dependency custom status line for **Antigravity CLI (`agy`)** that displays live **context window usage** and **account quota** right-aligned at the bottom of your terminal.

```text
                                Ctx: 149.3k/1.0M (14.2%)  |  5h: 86% (4h15m)  Wk: 96% (6d23h)
```

## Features

- **Context Window Tracking:** Shows `used / total` tokens and percentage used, updated automatically on every agent turn/state change.
- **5h & Weekly Quota:** Displays remaining percentage and reset countdown (`4h15m`, `6d23h`) for your `5h` and `weekly` quota buckets.
- **Right-Aligned HUD:** Uses `terminal_width` from `agy`'s JSON payload (with ANSI-aware length calculation) to pin stats cleanly to the bottom-right of your CLI.
- **Color-Coded Thresholds:**
  - **Context used:** Green (`< 60%`), Yellow (`60–84%`), Red (`>= 85%`)
  - **Quota remaining:** Green (`>= 50%`), Yellow (`20–49%`), Red (`< 20%`)
- **Zero External Dependencies:** Pure Python 3.10+ standard library. Works on Windows, macOS, and Linux.
- **Fail-Safe:** Handles empty, partial, or invalid JSON gracefully (exits `0`) so `agy` never disables the status line due to transient errors.

## Requirements

- **Antigravity CLI (`agy`)**
- **Python 3.10+**

## Installation

1. **Clone this repository:**

   ```bash
   git clone https://github.com/harshitm21/agy-hud.git
   cd agy-hud
   ```

2. **Configure `agy`:**

   Add the `statusLine` block to `~/.gemini/antigravity-cli/settings.json` (on Windows: `%USERPROFILE%\.gemini\antigravity-cli\settings.json`):

   **macOS / Linux:**
   ```json
   {
     "statusLine": {
       "type": "command",
       "command": "python3 /path/to/agy-hud/statusline.py",
       "stack_with_default": true
     }
   }
   ```

   **Windows:**
   ```json
   {
     "statusLine": {
       "type": "command",
       "command": "python C:\\path\\to\\agy-hud\\statusline.py",
       "stack_with_default": true
     }
   }
   ```

   > **Windows note:** Avoid wrapping the script path in inner quotes inside `"command"` if your path has no spaces, as `cmd /c` can pass literal quotes to Python.

3. **Start a new `agy` session** (or run `/statusline enable` inside an existing session).

## Configuration Options

In `settings.json` under `"statusLine"`:

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `type` | `string` | `"command"` | Must be `"command"`. |
| `command` | `string` | — | Command `agy` runs on state changes (receives JSON on `stdin`). |
| `stack_with_default` | `boolean` | `false` | `true` keeps the built-in status line and renders `agy-hud` below it. |
| `padding` | `integer` | `0` | Blank lines above the status line. |
| `enabled` | `boolean` | `true` | Set to `false` to temporarily fall back to the built-in status line. |

### Useful `agy` Slash Commands

- `/statusline` — Toggle the status line on or off
- `/statusline enable` / `/statusline off` — Explicitly enable or disable
- `/statusline delete` — Remove custom configuration and revert to default
- `/context` — Open the full interactive context breakdown panel
- `/usage` — View full quota details

## How It Works

Whenever agent state changes, `agy` pipes a JSON payload to `statusline.py` via `stdin` containing `context_window`, `quota`, and `terminal_width`. `statusline.py` formats the metrics, strips ANSI escape codes when computing visible width, and left-pads with spaces so the HUD stays aligned on the bottom-right without wrapping.

> **Note:** `agy` invokes custom `statusLine` scripts on agent state changes (throttled to 300ms, 5s timeout), so stats update automatically after every message/turn rather than on a background idle timer.

## Testing

Run the unit test suite:

```bash
python -m unittest -v test_statusline.py
```

Test rendering manually with a sample JSON payload:

```bash
echo '{"terminal_width":100,"context_window":{"total_input_tokens":50000,"total_output_tokens":10000,"context_window_size":1000000,"used_percentage":6.0},"quota":{"gemini-5h":{"remaining_fraction":0.86,"reset_in_seconds":3600}}}' | python statusline.py
```
