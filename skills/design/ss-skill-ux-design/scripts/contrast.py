#!/usr/bin/env python3
"""WCAG contrast check for hex colours.

Usage: contrast.py FOREGROUND BACKGROUND [FOREGROUND BACKGROUND ...]
Exits 1 if any pair is below 4.5:1, the AA minimum for normal text.
"""
import re
import sys


def luminance(value: str) -> float:
    digits = value.strip().lstrip("#")
    if len(digits) == 3:
        digits = "".join(c * 2 for c in digits)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", digits):
        raise ValueError(f"not a 3 or 6 digit hex colour: {value}")
    channels = [int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def ratio(first: str, second: str) -> float:
    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def main(args: list[str]) -> int:
    if not args or len(args) % 2:
        print(__doc__, file=sys.stderr)
        return 2
    failed = False
    for foreground, background in zip(args[::2], args[1::2]):
        try:
            # Compare the unrounded value: 4.499 must not pass as 4.5.
            value = ratio(foreground, background)
        except ValueError as error:
            print(error, file=sys.stderr)
            return 2
        if value >= 7:
            verdict = "AAA text"
        elif value >= 4.5:
            verdict = "AA text"
        elif value >= 3:
            verdict = "large text and controls only"
        else:
            verdict = "FAIL"
        failed |= value < 4.5
        print(f"{foreground} on {background}: {value:.2f}:1  {verdict}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
