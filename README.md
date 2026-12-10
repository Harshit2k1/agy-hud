# agy-hud — Custom Status Line for Antigravity CLI (`agy`)

A lightweight, zero-dependency **custom status line (HUD)** for **Google Antigravity CLI (`agy`)** that displays live **context window usage**, **token consumption**, and **5-hour / weekly quota limits** right-aligned at the bottom of your terminal.

![agy-hud custom status line in Antigravity CLI showing context window usage and 5h and weekly quota](agy.png)

```text
                                Ctx: 149.3k/1.0M (14.2%)  |  5h: 86% (4h15m)  Wk: 96% (6d23h)
```

## Features

- **Real-Time Context Window Monitor:** Displays `used / total` tokens and percentage used, updating automatically on every agent turn and state change so you always know how much context remains.
- **5-Hour & Weekly Quota Tracker:** Shows remaining quota percentage and reset countdowns (`4h15m`, `6d23h`) for both your `5h` and `weekly` Antigravity usage buckets.
- **Right-Aligned Terminal HUD:** Reads `terminal_width` from `agy`'s JSON payload (using ANSI-aware length calculation) to pin stats cleanly to the bottom-right of your terminal without wrapping.
- **Color-Coded Status Thresholds:**
  - **Context used:** Green (`< 60%`), Yellow (`60–84%`), Red (`>= 85%`)
  - **Quota remaining:** Green (`>= 50%`), Yellow (`20–49%`), Red (`< 20%`)
- **Zero External Dependencies:** Built with pure Python 3.10+ standard library. Works out of the box on **Windows**, **macOS**, and **Linux**.
- **Fail-Safe Execution:** Gracefully handles empty, partial, or invalid JSON (always exits `0`) so `agy` never disables your status line due to transient errors.

## Requirements

- **Antigravity CLI (`agy`)**
- **Python 3.10+**

## Installation & Setup

1. **Clone this repository:**

   ```bash
   git clone https://github.com/harshitm21/agy-hud.git
   cd agy-hud
   ```

2. **Configure `agy` `statusLine`:**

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

3. **Activate the status line:**

   Start a new `agy` session, or run `/statusline enable` inside an existing Antigravity CLI session.

## Configuration Options (`settings.json`)

Configure behavior in `settings.json` under `"statusLine"`:

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `type` | `string` | `"command"` | Must be `"command"`. |
| `command` | `string` | — | Command `agy` runs on state changes (receives JSON on `stdin`). |
| `stack_with_default` | `boolean` | `false` | `true` keeps the built-in Antigravity status line and renders `agy-hud` below it. |
| `padding` | `integer` | `0` | Blank lines above the status line. |
| `enabled` | `boolean` | `true` | Set to `false` to temporarily fall back to the built-in status line. |

### Useful Antigravity CLI (`agy`) Slash Commands

- `/statusline` — Toggle the custom status line on or off
- `/statusline enable` / `/statusline off` — Explicitly enable or disable the status line
- `/statusline delete` — Remove custom configuration and revert to the default status bar
- `/context` — Open the full interactive context window breakdown panel
- `/usage` — View detailed 5h and weekly quota usage

## How It Works

Whenever agent state changes, `agy` pipes a JSON payload to `statusline.py` via `stdin` containing `context_window`, `quota`, and `terminal_width`. `statusline.py` formats the context and quota metrics, strips ANSI escape codes when computing visible width, and left-pads with spaces so the HUD stays aligned on the bottom-right without line wrapping.

> **Note:** `agy` invokes custom `statusLine` scripts on agent state changes (throttled to 300ms, 5s timeout), so stats update automatically after every message/turn rather than on a background idle timer.

## Testing & Verification

Run the unit test suite:

```bash
python -m unittest -v test_statusline.py
```

Test rendering manually with a sample JSON payload:

```bash
echo '{"terminal_width":100,"context_window":{"total_input_tokens":50000,"total_output_tokens":10000,"context_window_size":1000000,"used_percentage":6.0},"quota":{"gemini-5h":{"remaining_fraction":0.86,"reset_in_seconds":3600}}}' | python statusline.py
```
