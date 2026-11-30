"""Record kinds and generator models for the Creative Studio."""

from typing import Annotated, Literal, Self, get_args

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
