"""tools/qwen4_effort_map.py - let a Qwen4 pack's chat template accept the reasoning_effort values OpenAI-style clients send.

The Qwen4-35B-A3B template accepts only xhigh / high / low / off and raises on anything else, so a client that sends
reasoning_effort "medium" (the OpenAI default in many tools) gets HTTP 400 "Unexpected reasoning effort medium".  This
inserts one line after the template's `reasoning_effort` default that maps medium->high, max->xhigh, minimal->low and
none->off.  Idempotent: a template that already has the line is left alone.

    python terminal/tools/qwen4_effort_map.py model-work/pack-trunk40/tokenizer/chat_template.jinja
"""
import sys
from pathlib import Path

ANCHOR = "{%- set reasoning_effort = reasoning_effort | default(none) -%}"
LINE = ("{%- set reasoning_effort = {'medium': 'high', 'max': 'xhigh', 'minimal': 'low', 'none': 'off'}"
        ".get(reasoning_effort, reasoning_effort) if reasoning_effort is string else reasoning_effort -%}")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    p = Path(sys.argv[1])
    raw = p.read_bytes()
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    text = raw.decode("utf-8")
    if LINE in text:
        print(f"{p}: already mapped")
        return 0
    if ANCHOR not in text:
        print(f"{p}: anchor not found - not a Qwen4 template this script knows; left unchanged", file=sys.stderr)
        return 1
    text = text.replace(ANCHOR, ANCHOR + nl.decode() + LINE, 1)
    p.write_bytes(text.encode("utf-8"))
    print(f"{p}: reasoning_effort mapping added")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
