# agy-statusline

Custom status line script for Antigravity CLI (`agy`).

## Features

- Remaining context window percentage (`context_window.remaining_percentage`)
- 5-hour and weekly quota usage (`quota`)
- Current working directory (`workspace.current_dir`, shortened for narrow terminals)
- CLI version (`version`)

## Usage

Add to `~/.gemini/antigravity-cli/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "~/.gemini/antigravity-cli/agy-statusline/statusline.py",
    "enabled": true,
    "padding": 0,
    "stack_with_default": true
  }
}
```

## Peer Auto-Sync

Set `AGY_STATUSLINE_PEER=<ssh-host>` in `~/.config/agy-statusline-sync.env` and pair `sync-peer.sh push-notify` with a `systemd --user` `.path` unit watching `.git/logs/refs/remotes/origin/main` so every `git push` automatically triggers `git pull --ff-only` on the peer host.
