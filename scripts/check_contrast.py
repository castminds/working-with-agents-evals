"""Check the theme colors against the WCAG 2.2 AA contrast minimums.

Reads the site's stylesheets and tests every text color on every background
in each theme. It also fails if a rule uses a color that is not a theme token,
because that color would not be tested.
Run from the repository root:
    python3 -m scripts.check_contrast
"""
import re
import sys
from collections import namedtuple
from itertools import product
from pathlib import Path

STYLES = (
    Path(__file__).resolve().parent.parent
    / "frontend" / "src" / "assets" / "styles"
)
# Each stylesheet defines its colors twice, once for each of these themes.
STYLESHEETS = {
    "theme.css": ("Light", "Dark"),
    "presentation.css": ("Slides", "Printed slides"),
}
TEXT_MINIMUM = 4.5
CONTROL_MINIMUM = 3.0

# A color, the background behind it, and the lowest contrast allowed.
Pair = namedtuple("Pair", "color background minimum")

BACKGROUNDS = ("background", "surface", "raised", "sage")
TEXT_COLORS = ("text", "text-muted", "accent", "pass", "fail")
# Large figures need only the lower minimum that WCAG sets for large text.
CONTROL_COLORS = ("focus", "control-border", "figure")
# These colors are used only with each other.
FIXED_PAIRS = [
    Pair("on-strong", "strong", TEXT_MINIMUM),
    Pair("on-second", "second", TEXT_MINIMUM),
    Pair("on-badge", "badge", TEXT_MINIMUM),
    Pair("on-footer", "footer", TEXT_MINIMUM),
    Pair("text", "marker", TEXT_MINIMUM),
]
# These only decorate. Words next to them always carry the same meaning.
DECORATIVE = {"divider", "leaf", "amber", "brick"}


def pair_with_backgrounds(colors, minimum):
    """Return each color paired with every background."""
    return [
        Pair(color, background, minimum)
        for color, background in product(colors, BACKGROUNDS)
    ]


def list_pairs():
    """Return every pair of colors the site relies on."""
    return (pair_with_backgrounds(TEXT_COLORS, TEXT_MINIMUM)
            + pair_with_backgrounds(CONTROL_COLORS, CONTROL_MINIMUM)
            + FIXED_PAIRS)


def read_themes(css, names):
    """Return the color tokens of a stylesheet's two themes, by name."""
    blocks = re.findall(r":root \{(.*?)\}", css, re.DOTALL)
    tokens = [
        dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6});", block))
        for block in blocks
    ]
    first, second = [colors for colors in tokens if colors]
    return dict(zip(names, (first, first | second)))


def find_untested_colors(css, tokens):
    """Return each color that no contrast pair covers."""
    # Find theme colors that are missing from the list of pairs.
    pairs = list_pairs()
    tested = {pair.color for pair in pairs}
    tested |= {pair.background for pair in pairs}
    untested = sorted(set(tokens) - tested - DECORATIVE)

    # Find colors written directly in a rule instead of as a token.
    rules = re.sub(r"--[\w-]+:[^;]+;", "", css)
    return untested + re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", rules)


def find_luminance(color):
    """Return the WCAG relative luminance of a hex color."""
    # Read the red, green, and blue parts of a color such as #1a2b3c.
    parts = [int(color[start:start + 2], 16) / 255 for start in (1, 3, 5)]

    # These constants come from the WCAG definition of relative luminance.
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
    ratios = {
        pair: find_contrast(tokens[pair.color], tokens[pair.background])
        for pair in list_pairs()
    }

    # Report each pair that is too faint.
    failures = [pair for pair in ratios if ratios[pair] < pair.minimum]
    for pair in failures:
        print(f"FAIL {name}: --{pair.color} on --{pair.background} is "
              f"{ratios[pair]:.2f}:1, needs {pair.minimum}:1")

    # Report the total and the text that is hardest to read.
    text_pairs = [pair for pair in ratios if pair.minimum == TEXT_MINIMUM]
    faintest = min(text_pairs, key=ratios.get)
    print(f"{name}: {len(ratios) - len(failures)} of {len(ratios)} pairs "
          f"pass. Lowest text contrast is {ratios[faintest]:.2f}:1, "
          f"--{faintest.color} on --{faintest.background}.")
    return len(failures)


def check_stylesheet(file_name, theme_names):
    """Check a stylesheet's themes and return the number of problems."""
    css = (STYLES / file_name).read_text(encoding="utf-8")
    themes = read_themes(css, theme_names)
    untested = find_untested_colors(css, themes[theme_names[0]])
    for color in untested:
        print(f"FAIL: {color} is not covered by a contrast pair")
    return len(untested) + sum(
        check_theme(name, tokens) for name, tokens in themes.items()
    )


def main():
    """Check every stylesheet and return the number of problems."""
    return sum(
        check_stylesheet(file_name, theme_names)
        for file_name, theme_names in STYLESHEETS.items()
    )


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
