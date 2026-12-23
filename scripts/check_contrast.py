"""Check the theme colors against the WCAG 2.2 AA contrast minimums.

Reads frontend/assets/css/theme.css and tests every text color on every
background in both themes. It also fails if a rule uses a color that is not
a theme token, because that color would not be tested.
Run from the repository root:
    python3 -m scripts.check_contrast
"""
import re
import sys
from itertools import product
from pathlib import Path

THEME = (
    Path(__file__).resolve().parent.parent
    / "frontend" / "assets" / "css" / "theme.css"
)
TEXT_MINIMUM = 4.5
CONTROL_MINIMUM = 3.0

BACKGROUNDS = ("background", "surface")
TEXT_COLORS = ("text", "text-muted", "pass", "fail")
CONTROL_COLORS = ("focus", "control-border")
# These colors are used only with each other.
FIXED_PAIRS = (("on-strong", "strong", TEXT_MINIMUM),)
# This line only decorates, so WCAG sets no minimum for it.
DECORATIVE = {"divider"}


def list_pairs():
    """Return each (foreground, background, minimum) the site relies on."""
    return [
        *((color, background, TEXT_MINIMUM)
          for color, background in product(TEXT_COLORS, BACKGROUNDS)),
        *((color, background, CONTROL_MINIMUM)
          for color, background in product(CONTROL_COLORS, BACKGROUNDS)),
        *FIXED_PAIRS,
    ]


def read_themes(css):
    """Return the color tokens of the light and dark themes."""
    blocks = re.findall(r":root \{(.*?)\}", css, re.DOTALL)
    tokens = [
        dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6});", block))
        for block in blocks
    ]
    light, dark = [colors for colors in tokens if colors]
    return {"Light": light, "Dark": light | dark}


def find_untested_colors(css, tokens):
    """Return each color that no contrast pair covers."""
    tested = {name for pair in list_pairs() for name in pair[:2]}
    untested = sorted(set(tokens) - tested - DECORATIVE)
    rules = re.sub(r"--[\w-]+:[^;]+;", "", css)
    return untested + re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", rules)


def find_luminance(color):
    """Return the WCAG relative luminance of a hex color."""
    parts = [int(color[start:start + 2], 16) / 255 for start in (1, 3, 5)]
    red, green, blue = [
        part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4
        for part in parts
    ]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def find_contrast(first, second):
    """Return the contrast ratio between two hex colors."""
    dark, light = sorted((find_luminance(first), find_luminance(second)))
    return (light + 0.05) / (dark + 0.05)


def check_theme(name, tokens):
    """Print a theme's results and return the number of failures."""
    ratios = [
        (find_contrast(tokens[color], tokens[background]), color, background,
         minimum)
        for color, background, minimum in list_pairs()
    ]
    failures = [result for result in ratios if result[0] < result[3]]
    for ratio, color, background, minimum in failures:
        print(f"FAIL {name}: --{color} on --{background} is {ratio:.2f}:1, "
              f"needs {minimum}:1")
    lowest, color, background, _ = min(
        result for result in ratios if result[3] == TEXT_MINIMUM
    )
    print(f"{name}: {len(ratios) - len(failures)} of {len(ratios)} pairs "
          f"pass. Lowest text contrast is {lowest:.2f}:1, --{color} on "
          f"--{background}.")
    return len(failures)


def main():
    """Check both themes and return the number of problems."""
    css = THEME.read_text(encoding="utf-8")
    themes = read_themes(css)
    untested = find_untested_colors(css, themes["Light"])
    for color in untested:
        print(f"FAIL: {color} is not covered by a contrast pair")
    return len(untested) + sum(
        check_theme(name, tokens) for name, tokens in themes.items()
    )


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
