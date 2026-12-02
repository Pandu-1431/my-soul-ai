"""Ready-made plans for goals the owner repeats. `{goal}` in an instruction is the owner's goal."""

from dataclasses import dataclass

from app.orchestrator.planner import PlannedStep


@dataclass(frozen=True)
class Template:
    id: str
    name: str
    description: str
    steps: tuple[tuple[str, str, str, bool], ...]  # department, title, instruction, research


TEMPLATES: tuple[Template, ...] = (
    Template(
        "upsc_week",
        "UPSC study week",
        "A week of study blocks, syllabus-linked current affairs, gap tracking and a schedule.",
        (
            (
                "upsc",
                "Weekly study plan",
                "Build a 7-day UPSC study plan for this goal: {goal}. "
                "Give daily subjects, revision slots and one answer-writing task.",
                False,
            ),
            (
                "newspaper",
                "Current affairs for the week",
                "List the current-affairs themes this "
                "week most relevant to the syllabus for: {goal}. Separate facts from uncertainty.",
                True,
            ),
            (
                "progress",
                "Gaps and checkpoints",
                "From the plan so far, name the measurable "
                "checkpoints and the likely weak areas to review on Sunday for: {goal}.",
                False,
            ),
            (
                "daily_life",
                "Time-blocked schedule",
                "Turn the plan into a realistic daily schedule with breaks for: {goal}.",
                False,
            ),
        ),
    ),
    Template(
        "f9_launch",
        "F9 launch",
        "Market and technology context, the offer, launch content and a budget view.",
        (
            (
                "global_intelligence",
                "Market and technology context",
                "Summarise the market and technology context relevant to this F9 launch: {goal}.",
                True,
            ),
            (
                "f9",
                "Offer, pricing and pipeline",
                "Define the offer, pricing options, target "
                "clients and a follow-up pipeline for: {goal}.",
                False,
            ),
            (
                "creative",
                "Launch content",
                "Draft launch messaging, a post and poster brief for: "
                "{goal}, using the offer above.",
                False,
            ),
            (
                "finance",
                "Budget and risks",
                "Estimate a simple budget, break-even and the main "
                "financial risks for: {goal}. No guaranteed returns.",
                False,
            ),
        ),
    ),
    Template(
        "ngo_event",
        "NGO event",
        "Event plan with volunteers and compliance, campaign materials and a timeline.",
        (
            (
                "ngo",
                "Event plan",
                "Plan this event: {goal}. Cover purpose, volunteers needed, "
                "permissions and compliance, and a go/no-go checklist.",
                False,
            ),
            (
                "creative",
                "Campaign materials",
                "Draft a poster brief, a social caption and a volunteer call-out for: {goal}.",
                False,
            ),
            (
                "daily_life",
                "Timeline and reminders",
                "Build a countdown timeline with reminders for: {goal}.",
                False,
            ),
        ),
    ),
    Template(
        "career_sprint",
        "Career sprint",
        "Roles and skill gaps, communication practice and measurable progress.",
        (
            (
                "career",
                "Roles and skill gaps",
                "Identify target roles and the skill gaps for: {goal}.",
                True,
            ),
            (
                "languages",
                "Communication practice",
                "Plan English or Hindi practice that supports the roles above for: {goal}.",
                False,
            ),
            (
                "progress",
                "Measurable milestones",
                "Set weekly milestones and how to measure progress for: {goal}.",
                False,
            ),
        ),
    ),
)

BY_ID = {t.id: t for t in TEMPLATES}


def steps_for(template: Template, goal: str, research: bool) -> list[PlannedStep]:
    """Template steps with the goal filled in. Research runs only where the template wants it
    AND the owner switched research on."""
    return [
        PlannedStep(dept, title, instruction.replace("{goal}", goal), research and wants)
        for dept, title, instruction, wants in template.steps
    ]
