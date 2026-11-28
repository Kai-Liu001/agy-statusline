#!/usr/bin/python3
import json
import os
import sys

# ANSI 16-color helpers
R = "\033[0m"
B = "\033[1m"
D = "\033[2m"
FG_RED = "\033[91m"
FG_GREEN = "\033[92m"
FG_YELLOW = "\033[93m"
FG_BLUE = "\033[94m"
FG_CYAN = "\033[96m"
FG_WHITE = "\033[97m"
FG_GRAY = "\033[90m"


def color_remaining(pct):
    if pct < 15:
        return FG_RED
    if pct < 40:
        return FG_YELLOW
    return FG_GREEN


def color_used(pct):
    if pct >= 85:
        return FG_RED
    if pct >= 60:
        return FG_YELLOW
    return FG_GREEN


def shorten_path(path, max_len=45):
    if not path:
        return "~"
    home = os.path.expanduser("~")
    if path == home:
        path = "~"
    elif path.startswith(home + "/"):
        path = "~" + path[len(home):]
    if len(path) <= max_len:
        return path
    parts = path.split("/")
    if len(parts) <= 3:
        return path
    prefix = parts[0] if parts[0] else ""
    tail = "/".join(parts[-2:])
    return f"{prefix}/…/{tail}" if prefix else f"/…/{tail}"


def pick_quota_buckets(quota, model_str):
    if not isinstance(quota, dict) or not quota:
        return None, None, []

    families = []
    for fam in ("gemini", "claude", "gpt", "openai"):
        if fam in model_str:
            families.append(fam)

    five_h = []
    weekly = []
    others = []

    for key, info in quota.items():
        if not isinstance(info, dict) or info.get("disabled"):
            continue
        rem = info.get("remaining_fraction")
        if rem is None:
            continue
        try:
            rem_f = float(rem)
        except (TypeError, ValueError):
            continue

        k = key.lower()
        ris = info.get("reset_in_seconds")
        fam_match = any(f in k for f in families) if families else False
        entry = (fam_match, rem_f, key, info)

        if any(t in k for t in ("5h", "5-h", "5_h", "5hour", "5-hour", "five", "short", "session", "rolling")):
            five_h.append(entry)
        elif any(t in k for t in ("week", "7d")):
            weekly.append(entry)
        elif isinstance(ris, (int, float)) and 0 < ris <= 21600:
            five_h.append(entry)
        elif isinstance(ris, (int, float)) and ris > 21600:
            weekly.append(entry)
        else:
            others.append(entry)

    def choose(items):
        if not items:
            return None
        # Prefer active model family, then lowest remaining fraction (highest usage)
        items.sort(key=lambda x: (not x[0], x[1]))
        return items[0]

    return choose(five_h), choose(weekly), others


def fmt_used(entry):
    if entry is None:
        return f"{FG_GRAY}--{R}"
    rem_f = entry[1]
    used = max(0.0, min(100.0, (1.0 - rem_f) * 100.0))
    c = color_used(used)
    return f"{c}{B}{used:.0f}%{R}"


def main():
    raw = sys.stdin.read().strip()
    try:
        data = json.loads(raw) if raw else {}
    except Exception:
        data = {}

    cols = int(data.get("terminal_width") or 120)

    # 1. Context remaining %
    cw = data.get("context_window") or {}
    rem_pct = cw.get("remaining_percentage")
    if rem_pct is None and cw.get("used_percentage") is not None:
        try:
            rem_pct = max(0.0, 100.0 - float(cw["used_percentage"]))
        except (TypeError, ValueError):
            rem_pct = None

    if rem_pct is not None:
        rem_val = max(0.0, min(100.0, float(rem_pct)))
        ctx_str = f"{FG_GRAY}ctx left {color_remaining(rem_val)}{B}{rem_val:.1f}%{R}"
    else:
        ctx_str = f"{FG_GRAY}ctx left {FG_WHITE}--{R}"

    # 2. 5-hour & weekly usage
    model = data.get("model") or {}
    model_str = f"{model.get('id', '')} {model.get('display_name', '')}".lower()
    b5, bwk, others = pick_quota_buckets(data.get("quota") or {}, model_str)

    if b5 is not None or bwk is not None or not others:
        quota_str = (
            f"{FG_GRAY}5h used {R}{fmt_used(b5)}"
            f"{FG_GRAY} · wk used {R}{fmt_used(bwk)}"
        )
    else:
        parts = [f"{FG_GRAY}{e[2]} used {R}{fmt_used(e)}" for e in others[:2]]
        quota_str = f"{FG_GRAY} · {R}".join(parts)

    # 3. Current directory
    ws = data.get("workspace") or {}
    cwd = ws.get("current_dir") or data.get("cwd") or ""
    max_path_len = 28 if cols < 95 else 48
    dir_str = f"{FG_CYAN}{shorten_path(cwd, max_path_len)}{R}"

    # 4. CLI version
    ver = data.get("version") or ""
    ver_str = f"{FG_GRAY}agy v{ver}{R}" if ver else f"{FG_GRAY}agy{R}"

    sep = f"{FG_GRAY} │ {R}"
    print(f"{ctx_str}{sep}{quota_str}{sep}{dir_str}{sep}{ver_str}")


if __name__ == "__main__":
    main()
