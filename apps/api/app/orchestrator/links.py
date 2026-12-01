"""Which departments work together and why (blueprint diagram 03, the two-way arrows)."""

# (department, department, what they exchange)
EDGES: tuple[tuple[str, str, str], ...] = (
    ("global_intelligence", "newspaper", "Current affairs"),
    ("newspaper", "upsc", "Syllabus relevance"),
    ("upsc", "progress", "Learning records"),
    ("progress", "career", "Skill gaps"),
    ("career", "languages", "Communication skills"),
    ("global_intelligence", "f9", "Technology opportunities"),
    ("f9", "ngo", "Project coordination"),
    ("global_intelligence", "finance", "Economic context"),
    ("ngo", "creative", "Campaign materials"),
    ("f9", "creative", "Business content"),
    ("daily_life", "progress", "Tasks and schedules"),
)


def partners(department_id: str) -> dict[str, str]:
    """Linked departments -> what they exchange with this one."""
    found: dict[str, str] = {}
    for a, b, label in EDGES:
        if a == department_id:
            found[b] = label
        elif b == department_id:
            found[a] = label
    return found


def link_label(a: str, b: str) -> str | None:
    return partners(a).get(b)
