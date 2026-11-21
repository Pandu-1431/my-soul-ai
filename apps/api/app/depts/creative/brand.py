"""Brand-kit maths: WCAG 2.1 contrast and the modular type scale (mirrored in brand.ts)."""

from decimal import ROUND_HALF_UP, Decimal

from app.depts.creative.schemas import BrandKit, ContrastOut, MatrixCell, Role

DEFAULT_COLORS: dict[Role, str] = {"background": "#FFFFFF", "text": "#111111"}


def round_half_up(value: float, places: int) -> float:
    """Round like JavaScript's Math.round (31.25 → 31.3), so the browser shows the same."""
    step = Decimal(1).scaleb(-places)
    return float(Decimal(repr(value)).quantize(step, rounding=ROUND_HALF_UP))


def channel_linear(value: int) -> float:
    c = value / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel_linear(r) + 0.7152 * channel_linear(g) + 0.0722 * channel_linear(b)


def contrast_ratio(fg: str, bg: str) -> float:
    """(L_light + 0.05) / (L_dark + 0.05), rounded to 2 dp."""
    a, b = luminance(fg), luminance(bg)
    light, dark = max(a, b), min(a, b)
    return round_half_up((light + 0.05) / (dark + 0.05), 2)


def contrast(fg: str, bg: str) -> ContrastOut:
    ratio = contrast_ratio(fg, bg)
    return ContrastOut(
        ratio=ratio, aa_normal=ratio >= 4.5, aa_large=ratio >= 3.0, aaa_normal=ratio >= 7.0
    )


def type_scale(base: float, ratio: float, steps: int = 5) -> list[float]:
    """size_n = round(base × ratio^n, 1)."""
    return [round_half_up(base * ratio**n, 1) for n in range(steps)]


def matrix(kit: BrandKit) -> list[MatrixCell]:
    """Every palette colour as text on every other palette colour as background."""
    cells: list[MatrixCell] = []
    for fg in kit.palette:
        for bg in kit.palette:
            if fg is bg:
                continue
            result = contrast(fg.hex, bg.hex)
            cells.append(
                MatrixCell(
                    **result.model_dump(),
                    fg_name=fg.name,
                    fg_hex=fg.hex,
                    bg_name=bg.name,
                    bg_hex=bg.hex,
                )
            )
    return cells


def role_colors(kit: BrandKit | None, overrides: dict[Role, str]) -> dict[Role, str]:
    """The colour used for each role: overrides, then the brand palette, then defaults.
    A missing primary falls back to the text colour; secondary/accent to primary."""
    colors: dict[Role, str] = {}
    for entry in kit.palette if kit else []:
        colors.setdefault(entry.role, entry.hex.upper())
    colors.update({role: value.upper() for role, value in overrides.items()})
    colors.setdefault("background", DEFAULT_COLORS["background"])
    colors.setdefault("text", DEFAULT_COLORS["text"])
    colors.setdefault("primary", colors["text"])
    colors.setdefault("secondary", colors["primary"])
    colors.setdefault("accent", colors["primary"])
    return colors
