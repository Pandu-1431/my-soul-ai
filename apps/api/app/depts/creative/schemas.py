"""Record kinds and generator models for the Creative Studio."""

from datetime import date as date_type
from datetime import datetime
from typing import Annotated, Any, Literal, Self, get_args

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from pydantic_core import PydanticCustomError

from app.depts.kit import ItemOut

Format = Literal[
    "caption", "poster_text", "certificate", "presentation_outline", "poem", "email_copy"
]
Tone = Literal["friendly", "formal", "inspiring", "playful"]
FORMATS: tuple[Format, ...] = get_args(Format)
MAX_BRIEF = 1500

Brief = Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAX_BRIEF)]
Line = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


class Certificate(BaseModel):
    """Fields printed on the certificate card (all optional while drafting)."""

    model_config = ConfigDict(extra="forbid")

    recipient: Line = ""
    title: Line = ""
    event: Line = ""
    date: Line = ""
    signatory: Line = ""


class Draft(BaseModel):
    """A piece of writing; the text itself lives in the item body."""

    model_config = ConfigDict(extra="forbid")

    format: Format
    tone: Tone = "friendly"
    brief: Brief = ""
    certificate: Certificate | None = None
    brief_id: int | None = None  # set when the draft came from a creative brief

    @model_validator(mode="after")
    def certificate_only_for_certificates(self) -> Self:
        if self.certificate is not None and self.format != "certificate":
            # PydanticCustomError keeps the error JSON-serialisable (a ValueError lands in ctx).
            raise PydanticCustomError(
                "certificate_format", "certificate fields are only for certificate drafts"
            )
        return self


class Template(BaseModel):
    """A reusable skeleton; its text lives in the item body."""

    model_config = ConfigDict(extra="forbid")

    format: Format


class GenerateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Format
    tone: Tone = "friendly"
    brief: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_BRIEF)
    ]
    save: bool = False
    title: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""


class GenerateOut(BaseModel):
    text: str
    connected: bool  # False: the text is a labelled template, not AI writing
    note: str = Field(default="", description="Why a template was used instead of AI")
    item: ItemOut | None = None


# M9b: brand kit, creative brief, designs and the content calendar

Brand = Literal["f9tech", "ngo", "personal", "other"]
Role = Literal["primary", "secondary", "accent", "text", "background"]
Channel = Literal["instagram", "linkedin", "x", "youtube_shorts", "facebook", "whatsapp_status"]
Objective = Literal["awareness", "engagement", "signups", "donations", "attendance"]
Stage = Literal["idea", "brief", "draft", "design", "review", "scheduled", "published"]
PostFormat = Literal["poster", "video", "carousel", "caption", "certificate_batch"]
TemplateName = Literal[
    "event_poster",
    "quote_card",
    "announcement",
    "carousel_slide",
    "yt_thumbnail",
    "story",
    "certificate",
]
Size = Literal[
    "ig_square_1080x1080",
    "ig_portrait_1080x1350",
    "story_1080x1920",
    "yt_thumb_1280x720",
    "a4_portrait",
    "a4_landscape",
    "linkedin_1200x627",
]

Hex = Annotated[str, StringConstraints(pattern=r"^#[0-9A-Fa-f]{6}$")]


Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
FontName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)]
Rule = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class PaletteColor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Short
    hex: Hex
    role: Role


class Fonts(BaseModel):
    """Google Fonts family names."""

    model_config = ConfigDict(extra="forbid")

    heading: FontName = "Poppins"
    body: FontName = "Inter"
    indic: FontName = "Noto Sans Telugu"


class Voice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    adjectives: list[Short] = Field(default_factory=list, max_length=3)
    do: list[Rule] = Field(default_factory=list, max_length=6)
    dont: list[Rule] = Field(default_factory=list, max_length=6)


class Pillar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Short
    target_share: int = Field(ge=0, le=100)


class BrandKit(BaseModel):
    """One per brand; the item title is the brand name."""

    model_config = ConfigDict(extra="forbid")

    brand: Brand
    palette: list[PaletteColor] = Field(min_length=1, max_length=8)
    fonts: Fonts = Field(default_factory=Fonts)
    type_scale_ratio: float = Field(default=1.25, ge=1.1, le=1.62)
    voice: Voice = Field(default_factory=Voice)
    tagline: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""
    logo_svg: str = Field(default="", max_length=50_000)
    handles: dict[
        Annotated[str, StringConstraints(max_length=30)],
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)],
    ] = Field(default_factory=dict, max_length=10)
    pillars: list[Pillar] = Field(default_factory=list, max_length=8)
    cadence: dict[Channel, int] = Field(default_factory=dict)

    @model_validator(mode="after")
    def check_shares_and_cadence(self) -> Self:
        if self.pillars and sum(p.target_share for p in self.pillars) != 100:
            raise PydanticCustomError("pillar_shares", "pillar target shares must sum to 100")
        if any(not 0 <= n <= 21 for n in self.cadence.values()):
            raise PydanticCustomError("cadence", "cadence must be 0-21 posts per week")
        return self


class CreativeBrief(BaseModel):
    """Kind `brief`: one objective, one key message. The deadline goes in `due_at`."""

    model_config = ConfigDict(extra="forbid")

    brand_id: int
    objective: Objective
    audience: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""
    key_message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=140)
    ]
    proof_points: list[Rule] = Field(default_factory=list, max_length=5)
    mandatories: list[
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    ] = Field(default_factory=list, max_length=8)
    channels: list[Channel] = Field(default_factory=list, max_length=6)
    cta: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""
    success_metric: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""


def _field(max_length: int) -> Any:
    return Field(default="", max_length=max_length)


class DesignFields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    headline: str = _field(90)
    subhead: str = _field(140)
    body: str = _field(400)
    date: str = _field(60)
    venue: str = _field(120)
    cta: str = _field(60)
    footer: str = _field(120)


class Design(BaseModel):
    """Kind `design`: a poster, card, thumbnail or certificate rendered in the browser."""

    model_config = ConfigDict(extra="forbid")

    template: TemplateName
    size: Size
    brand_id: int | None = None
    fields: DesignFields = Field(default_factory=DesignFields)
    image_asset_id: int | None = None
    color_overrides: dict[Role, Hex] = Field(default_factory=dict)
    ai_generated: bool = False
    alt_text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""


class Metrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reach: int = Field(default=0, ge=0)
    impressions: int = Field(default=0, ge=0)
    likes: int = Field(default=0, ge=0)
    comments: int = Field(default=0, ge=0)
    shares: int = Field(default=0, ge=0)
    saves: int = Field(default=0, ge=0)
    clicks: int = Field(default=0, ge=0)


class Post(BaseModel):
    """Kind `post`: a content-calendar entry. `due_at` is the publish time."""

    model_config = ConfigDict(extra="forbid")

    brand_id: int | None = None
    channel: Channel
    format: PostFormat = "caption"
    pillar: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""
    stage: Stage = "idea"
    brief_id: int | None = None
    draft_id: int | None = None
    design_id: int | None = None
    caption: str = Field(default="", max_length=2200)
    hashtags: list[
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
    ] = Field(default_factory=list, max_length=30)
    alt_text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    ai_generated: bool = False
    post_url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    metrics: Metrics = Field(default_factory=Metrics)


class Observance(BaseModel):
    """Kind `observance`: a festival or day the owner adds (dates move each year)."""

    model_config = ConfigDict(extra="forbid")

    date: date_type
    brands: list[Brand] = Field(default_factory=list, max_length=4)


# Endpoint models


class ContrastIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fg: Hex
    bg: Hex


class ContrastOut(BaseModel):
    ratio: float
    aa_normal: bool
    aa_large: bool
    aaa_normal: bool


class MatrixCell(ContrastOut):
    fg_name: str
    fg_hex: str
    bg_name: str
    bg_hex: str


class MatrixOut(BaseModel):
    cells: list[MatrixCell]
    type_scale: list[float]


class VoiceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    samples: list[
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2200)]
    ] = Field(min_length=1, max_length=3)


class VoiceSuggestion(BaseModel):
    adjectives: list[str] = Field(default_factory=list, max_length=3)
    do: list[str] = Field(default_factory=list, max_length=6)
    dont: list[str] = Field(default_factory=list, max_length=6)


class VoiceOut(VoiceSuggestion):
    connected: bool
    note: str = ""


class VariantsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Format = "caption"
    n: int = Field(default=3, ge=1, le=5)
    save: bool = False


class VariantAI(BaseModel):
    headline: str = Field(default="", max_length=300)
    body: str = Field(default="", max_length=2200)
    cta: str = Field(default="", max_length=120)
    hashtags: list[str] = Field(default_factory=list, max_length=15)
    alt_text: str = Field(default="", max_length=300)


class VariantsAI(BaseModel):
    variants: list[VariantAI] = Field(min_length=1, max_length=10)


class Variant(VariantAI):
    label: str = ""
    missing_mandatories: list[str] = Field(default_factory=list)


class VariantsOut(BaseModel):
    variants: list[Variant]
    connected: bool
    note: str = ""
    items: list[ItemOut] = Field(default_factory=list)


class Issue(BaseModel):
    code: Literal[
        "low_contrast",
        "missing_alt_text",
        "headline_too_long",
        "license_not_commercial",
        "ai_label_missing",
        "minor_without_consent",
    ]
    severity: Literal["error", "warning"]
    message: str


class CheckOut(BaseModel):
    issues: list[Issue]
    contrast: float
    headline_lines: int
    max_lines: int


class FillIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brief_id: int
    template: TemplateName = "event_poster"


class FillOut(BaseModel):
    fields: DesignFields
    connected: bool
    note: str = ""


class WeekOut(BaseModel):
    week_start: date_type
    posts: list[ItemOut]


class CadenceGap(BaseModel):
    week_start: date_type
    channel: Channel
    target: int
    count: int
    gap: int


class Consistency(BaseModel):
    weeks_met: int
    weeks: int
    share: float | None  # None when there is no cadence target


class PillarMix(BaseModel):
    pillar: str
    target: int | None
    count: int
    share: float
    deviation: float | None
    flagged: bool


class AtRisk(BaseModel):
    id: int
    title: str
    stage: Stage
    due_at: datetime


class ObservanceOut(BaseModel):
    date: date_type
    name: str
    source: Literal["fixed", "owner"]


class BriefDue(BaseModel):
    post_id: int
    brief_due: date_type


class CalendarOut(BaseModel):
    start: date_type
    end: date_type
    weeks: list[WeekOut]
    unscheduled: list[ItemOut]
    cadence_gaps: list[CadenceGap]
    consistency: Consistency
    pillar_mix: list[PillarMix]
    at_risk: list[AtRisk]
    observances: list[ObservanceOut]
    brief_due: list[BriefDue]


class IdeasIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brand_id: int
    month: Annotated[str, StringConstraints(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]
    n: int = Field(default=6, ge=1, le=12)


class Idea(BaseModel):
    title: str = Field(max_length=200)
    pillar: str = Field(default="", max_length=40)
    channel: Channel = "instagram"
    date: date_type


class IdeasAI(BaseModel):
    ideas: list[Idea] = Field(min_length=1, max_length=20)


class IdeasOut(BaseModel):
    ideas: list[Idea]
    connected: bool
    note: str = ""
