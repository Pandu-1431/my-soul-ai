"""Design layout constants, the text-fit estimate and the pre-publish checks.
Sizes and fit rules are mirrored in poster.ts (the browser renders the SVG)."""

import math
import re
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from app.depts.creative.brand import contrast_ratio, role_colors
from app.depts.creative.schemas import (
    BrandKit,
    CheckOut,
    Design,
    DesignFields,
    Issue,
    Size,
)


@dataclass(frozen=True)
class Layout:
    width: int
    height: int
    margin: int
    headline_px: int


# Platform sizes; A4 at 150 dpi. Last checked 2026-11-20.
LAYOUTS: dict[Size, Layout] = {
    "ig_square_1080x1080": Layout(1080, 1080, 80, 72),
    "ig_portrait_1080x1350": Layout(1080, 1350, 80, 80),
    "story_1080x1920": Layout(1080, 1920, 80, 88),
    "yt_thumb_1280x720": Layout(1280, 720, 64, 96),
    "a4_portrait": Layout(1240, 1754, 96, 88),
    "a4_landscape": Layout(1754, 1240, 96, 88),
    "linkedin_1200x627": Layout(1200, 627, 64, 56),
}
HEADLINE_MAX_LINES = 3
LARGE_TEXT_PX = 24
GLYPH_WIDTH = 0.55
INDIC_GLYPH_WIDTH = 0.65  # Telugu / Devanagari glyphs run wider
INDIC = re.compile(r"[ऀ-෿]")
AI_LABEL = "ai-generated"
NON_COMMERCIAL = {"by-nc", "by-nc-sa", "by-nc-nd"}


def chars_per_line(width: int, margin: int, font_px: float, glyph: float = GLYPH_WIDTH) -> int:
    """floor((W − 2·margin) / (glyph × font_px)), at least 1."""
    return max(1, math.floor((width - 2 * margin) / (glyph * font_px)))


def lines_needed(text: str, per_line: int) -> int:
    return math.ceil(len(text) / per_line) if text else 0


def headline_fit(design: Design) -> tuple[int, int]:
    layout = LAYOUTS[design.size]
    headline = design.fields.headline
    glyph = INDIC_GLYPH_WIDTH if INDIC.search(headline) else GLYPH_WIDTH
    per_line = chars_per_line(layout.width, layout.margin, layout.headline_px, glyph)
    return lines_needed(headline, per_line), HEADLINE_MAX_LINES


def check(design: Design, kit: BrandKit | None, asset: dict[str, Any] | None) -> CheckOut:
    """The pre-publish self-check. `asset` is the linked asset record's data, if any."""
    issues: list[Issue] = []
    layout = LAYOUTS[design.size]
    colors = role_colors(kit, design.color_overrides)
    ratio = contrast_ratio(colors["primary"], colors["background"])
    minimum = 3.0 if layout.headline_px >= LARGE_TEXT_PX else 4.5
    if ratio < minimum:
        issues.append(
            Issue(
                code="low_contrast",
                severity="error",
                message=f"Headline contrast {ratio}:1 is below {minimum}:1.",
            )
        )
    if not design.alt_text:
        issues.append(
            Issue(
                code="missing_alt_text",
                severity="error",
                message="Add alt text describing the image for screen readers.",
            )
        )
    lines, max_lines = headline_fit(design)
    if lines > max_lines:
        issues.append(
            Issue(
                code="headline_too_long",
                severity="error",
                message=f"The headline needs {lines} lines; at most {max_lines} fit. Shorten it.",
            )
        )
    if asset is not None:
        license_ = str(asset.get("license", "")).lower()
        commercial_ok = asset.get("commercial_ok", license_ not in NON_COMMERCIAL)
        if kit is not None and kit.brand == "f9tech" and not commercial_ok:
            issues.append(
                Issue(
                    code="license_not_commercial",
                    severity="error",
                    message="The image's licence does not allow commercial use (F9 Tech).",
                )
            )
        if asset.get("minors_present") and not asset.get("consent_ref"):
            issues.append(
                Issue(
                    code="minor_without_consent",
                    severity="error",
                    message="A child appears in the image without a recorded parental consent.",
                )
            )
    if design.ai_generated:
        visible = " ".join(design.fields.model_dump().values()).lower()
        if AI_LABEL not in visible.replace("ai generated", AI_LABEL):
            issues.append(
                Issue(
                    code="ai_label_missing",
                    severity="error",
                    message='AI imagery must carry an "AI-generated" label (IT Rules 2026).',
                )
            )
    return CheckOut(issues=issues, contrast=ratio, headline_lines=lines, max_lines=max_lines)


class FillAI(BaseModel):
    """What the AI returns for "fill from brief" (lenient; trimmed to DesignFields limits)."""

    headline: str = ""
    subhead: str = ""
    body: str = ""
    date: str = ""
    venue: str = ""
    cta: str = ""
    footer: str = ""


FIELD_LIMITS = {
    "headline": 90,
    "subhead": 140,
    "body": 400,
    "date": 60,
    "venue": 120,
    "cta": 60,
    "footer": 120,
}


def trim_fields(raw: FillAI) -> DesignFields:
    return DesignFields(
        **{name: str(getattr(raw, name)).strip()[:limit] for name, limit in FIELD_LIMITS.items()}
    )
