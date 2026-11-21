"""Static reference tables for the NGO setup navigator, compliance calendar and ToC examples.

Rules are stored as data with a law reference and a source link, never hard-coded in the
calculations. Section and form names are the Income-tax Act 1961 names; the Income-tax
Act 2025 replaced it from 1 April 2026, so every entry says "verify" in the app. Fees are
left blank on purpose: no official figure was found, and the app never invents numbers.
"""

from dataclasses import dataclass, field
from typing import Any

IT_PORTAL = "https://www.incometax.gov.in"
MCA = "https://www.mca.gov.in"
AP_REGISTRATION = "https://registration.ap.gov.in"
DARPAN = "https://ngodarpan.gov.in"
FCRA = "https://fcraonline.nic.in"
TIN = "https://www.protean-tinpan.com"

FORMS = ("trust", "society", "section8")
CRITERIA = ("credibility", "cost", "flexibility", "change", "compliance")

# 1-5, higher is better for a small first-year NGO:
# credibility with CSR funders; low setup cost; governance flexibility;
# ease of changing the founding document; light compliance load.
FORM_SCORES: dict[str, dict[str, int]] = {
    "credibility": {"trust": 3, "society": 4, "section8": 5},
    "cost": {"trust": 4, "society": 3, "section8": 2},
    "flexibility": {"trust": 2, "society": 3, "section8": 4},
    "change": {"trust": 1, "society": 3, "section8": 4},
    "compliance": {"trust": 4, "society": 3, "section8": 1},
}


@dataclass(frozen=True)
class StepDef:
    key: str
    title: str
    phase: str
    authority: str
    documents: list[str]
    depends_on: list[str]
    description: str
    source_url: str | None = None


def _entity_steps(form: str) -> list[StepDef]:
    if form == "trust":
        return [
            StepDef(
                "trust_deed",
                "Draft and register the trust deed",
                "entity",
                "Sub-Registrar office (AP IGRS)",
                [
                    "Trust deed on stamp paper",
                    "ID and address proof of settlor and at least 2 trustees",
                    "Registered office address proof",
                    "Passport photos",
                ],
                [],
                "A public charitable trust is created by a registered deed (Registration Act "
                "1908). Andhra Pradesh has no general public-trusts act. The deed is hard to "
                "change later, so draft objects and trustee succession carefully.",
                AP_REGISTRATION,
            )
        ]
    if form == "society":
        return [
            StepDef(
                "society_bylaws",
                "Draft memorandum and bye-laws",
                "entity",
                "Founding members (at least 7)",
                ["Memorandum of association", "Rules and bye-laws", "Members' ID proofs"],
                [],
                "Agree objects, membership, governing-body elections and meetings in the "
                "bye-laws before filing.",
            ),
            StepDef(
                "society_registration",
                "Register the society",
                "entity",
                "District Registrar of Societies, Visakhapatnam",
                ["Signed memorandum and bye-laws", "Office address proof", "Covering letter"],
                ["society_bylaws"],
                "Registered under the Andhra Pradesh Societies Registration Act, 2001. "
                "Annual filings to the Registrar follow.",
                AP_REGISTRATION,
            ),
        ]
    return [
        StepDef(
            "dsc",
            "Digital signature certificates for directors",
            "entity",
            "Licensed certifying authority",
            ["PAN and Aadhaar of each proposed director", "Photo", "Email and mobile"],
            [],
            "Each of the (at least 2) directors needs a DSC to sign the MCA forms.",
        ),
        StepDef(
            "spice_plus",
            "Incorporate the Section 8 company (SPICe+)",
            "entity",
            "Ministry of Corporate Affairs (MCA)",
            ["INC-32 SPICe+", "INC-13 memorandum", "Articles", "Office proof", "Director KYC"],
            ["dsc"],
            "Companies Act 2013 s.8 with Companies (Incorporation) Rules 2014 r.19-22. Most "
            "credible form for CSR funders; AGM and ROC filings every year.",
            MCA,
        ),
    ]


def _common_steps(entity_key: str) -> list[StepDef]:
    return [
        StepDef(
            "pan",
            "Entity PAN (Form 49A)",
            "tax",
            "Income Tax Department via Protean / UTIITSL",
            ["Registration certificate", "Deed / memorandum copy", "Office address proof"],
            [entity_key],
            "The organisation's own PAN; needed for the bank account, 12A/80G and Darpan.",
            TIN,
        ),
        StepDef(
            "bank_account",
            "Bank account in the organisation's name",
            "banking",
            "Any scheduled bank",
            ["Registration certificate", "Entity PAN", "Resolution naming signatories"],
            ["pan"],
            "Every rupee goes through this account; keep receipts for each one.",
        ),
        StepDef(
            "provisional_12a_80g",
            "Provisional 12A/12AB and 80G registration (Form 10A)",
            "tax",
            "Income Tax Department (CIT Exemptions)",
            ["Registration certificate", "Deed / bye-laws / MoA", "Entity PAN"],
            ["pan"],
            "New entities get provisional registration valid for 3 years. Apply "
            "immediately after the PAN.",
            IT_PORTAL,
        ),
        StepDef(
            "darpan",
            "NGO Darpan unique ID",
            "identity",
            "NITI Aayog (NGO Darpan)",
            ["Entity PAN", "PAN of 3 office bearers (Aadhaar-linked)", "Registration certificate"],
            ["pan"],
            "Free unique ID, needed for government grants and later FCRA.",
            DARPAN,
        ),
        StepDef(
            "tan",
            "TAN (Form 49B), only once you deduct TDS",
            "tax",
            "Income Tax Department via Protean",
            ["Entity PAN", "Address proof"],
            ["pan"],
            "Needed only when you pay salaries or contractors and deduct TDS.",
            TIN,
        ),
        StepDef(
            "final_12a_80g",
            "Convert to regular 12AB / 80G (Form 10AB)",
            "tax",
            "Income Tax Department (CIT Exemptions)",
            ["Provisional registration orders", "Activity reports", "Accounts"],
            ["provisional_12a_80g"],
            "File at least 6 months before the provisional registration expires, or within "
            "6 months of starting activities, whichever is earlier.",
            IT_PORTAL,
        ),
        StepDef(
            "csr1",
            "CSR-1 registration on MCA",
            "funding",
            "Ministry of Corporate Affairs (signed by a practising CA/CS/CMA)",
            ["12A and 80G registrations", "Entity PAN", "Registration certificate"],
            ["provisional_12a_80g"],
            "Gives a CSR registration number. Companies usually also expect a 3-year track "
            "record (CSR Rules r.4(1)).",
            MCA,
        ),
        StepDef(
            "fcra",
            "FCRA registration (only after 3 years)",
            "funding",
            "Ministry of Home Affairs (FCRA)",
            ["Darpan ID", "3 years of audited accounts", "Activity reports"],
            ["darpan"],
            "Generally needs 3 years of existence and at least ₹15 lakh programme spend. Until "
            "then accept no foreign money, including from foreign-citizen NRIs.",
            FCRA,
        ),
    ]


def setup_steps(form: str) -> list[StepDef]:
    """The canonical ordered roadmap for one legal form."""
    entity = _entity_steps(form)
    return [*entity, *_common_steps(entity[-1].key)]


@dataclass(frozen=True)
class ObligationDef:
    code: str
    title: str
    law_ref: str
    frequency: str
    due_rule: dict[str, Any]
    applies_to: list[str]
    source_url: str | None = None


ALL_FORMS = ["trust", "society", "section8"]
VERIFY = " (1961-Act name; verify under the Income-tax Act 2025)"

OBLIGATIONS: list[ObligationDef] = [
    ObligationDef(
        "tds_deposit",
        "TDS deposit",
        "Income-tax Rules r.30" + VERIFY,
        "monthly",
        {"day": 7, "march_due_day": 30},
        ["tds"],
        IT_PORTAL,
    ),
    ObligationDef(
        "tds_return",
        "TDS return (24Q / 26Q)",
        "Income-tax Rules r.31A" + VERIFY,
        "quarterly",
        {"dates": [[7, 31], [10, 31], [1, 31], [5, 31]]},
        ["tds"],
        IT_PORTAL,
    ),
    ObligationDef(
        "form_10bd",
        "Statement of donations (Form 10BD)",
        "s.80G(5)(viii), r.18AB" + VERIFY,
        "yearly",
        {"month": 5, "day": 31},
        ALL_FORMS,
        IT_PORTAL,
    ),
    ObligationDef(
        "form_10be",
        "Donation certificates to donors (Form 10BE)",
        "s.80G(5)(ix), r.18AB" + VERIFY,
        "yearly",
        {"month": 5, "day": 31},
        ALL_FORMS,
        IT_PORTAL,
    ),
    ObligationDef(
        "audit_10b",
        "Audit report (Form 10B / 10BB)",
        "s.12A(1)(b), r.16CC/17B" + VERIFY,
        "yearly",
        {"month": 9, "day": 30},
        ALL_FORMS,
        IT_PORTAL,
    ),
    ObligationDef(
        "itr7",
        "Income-tax return (ITR-7)",
        "s.139(4A)" + VERIFY,
        "yearly",
        {"month": 10, "day": 31},
        ALL_FORMS,
        IT_PORTAL,
    ),
    ObligationDef(
        "renew_12a",
        "Convert provisional 12A to regular (Form 10AB)",
        "s.12A(1)(ac)(iii)" + VERIFY,
        "relative",
        {"anchor": "12A", "offset_months": -6},
        ALL_FORMS,
        IT_PORTAL,
    ),
    ObligationDef(
        "renew_80g",
        "Convert provisional 80G to regular (Form 10AB)",
        "s.80G(5)(iii)" + VERIFY,
        "relative",
        {"anchor": "80G", "offset_months": -6},
        ALL_FORMS,
        IT_PORTAL,
    ),
    ObligationDef(
        "agm",
        "Annual general meeting",
        "Companies Act 2013 s.96",
        "yearly",
        {"month": 9, "day": 30},
        ["section8"],
        MCA,
    ),
    ObligationDef(
        "adt1",
        "Auditor appointment (ADT-1)",
        "Companies Act 2013 s.139",
        "relative",
        {"anchor": "agm", "offset_days": 15},
        ["section8"],
        MCA,
    ),
    ObligationDef(
        "aoc4",
        "Financial statements (AOC-4)",
        "Companies Act 2013 s.137",
        "relative",
        {"anchor": "agm", "offset_days": 30},
        ["section8"],
        MCA,
    ),
    ObligationDef(
        "mgt7",
        "Annual return (MGT-7 / 7A)",
        "Companies Act 2013 s.92",
        "relative",
        {"anchor": "agm", "offset_days": 60},
        ["section8"],
        MCA,
    ),
    ObligationDef(
        "dir3_kyc",
        "Director KYC (DIR-3 KYC)",
        "Companies (Appointment of Directors) Rules r.12A",
        "yearly",
        {"month": 9, "day": 30},
        ["section8"],
        MCA,
    ),
    ObligationDef(
        "fc4",
        "FCRA annual return (FC-4)",
        "FCRA 2010 s.18, FCRA Rules r.17",
        "yearly",
        {"month": 12, "day": 31},
        ["fcra"],
        FCRA,
    ),
]


def obligations_for(form: str, tds: bool, fcra: bool) -> list[ObligationDef]:
    wanted = {form} | ({"tds"} if tds else set()) | ({"fcra"} if fcra else set())
    return [o for o in OBLIGATIONS if wanted & set(o.applies_to)]


@dataclass(frozen=True)
class TocExample:
    outcomes: list[str]
    indicators: list[dict[str, str]] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)


TOC_EXAMPLES: dict[str, TocExample] = {
    "beach_cleanup": TocExample(
        ["Target beaches stay cleaner between clean-ups", "Residents cut single-use plastic"],
        [
            {"level": "goal", "statement": "Less plastic reaches the sea off Vizag", "unit": "kg"},
            {
                "level": "outcome",
                "statement": "Litter found per 100 m at target beaches falls",
                "unit": "items/100 m",
                "means_of_verification": "Monthly transect count",
            },
            {
                "level": "output",
                "statement": "Waste collected and handed to GVMC",
                "unit": "kg",
                "means_of_verification": "Weighing log per event",
            },
        ],
        ["GVMC collects the bags the same day", "Weather allows monthly events"],
    ),
    "blood_camp": TocExample(
        ["Licensed blood centres meet local demand more often"],
        [
            {"level": "goal", "statement": "Fewer blood shortages in Visakhapatnam", "unit": ""},
            {
                "level": "outcome",
                "statement": "Repeat donors as a share of all donors",
                "unit": "%",
                "means_of_verification": "Blood centre donor records",
            },
            {
                "level": "output",
                "statement": "Units collected at our camps",
                "unit": "units",
                "means_of_verification": "Blood centre camp report",
            },
        ],
        ["A licensed blood centre partners for every camp"],
    ),
    "awareness": TocExample(
        ["Adolescent girls manage menstruation with knowledge and dignity"],
        [
            {"level": "goal", "statement": "Fewer school days missed due to periods", "unit": ""},
            {
                "level": "outcome",
                "statement": "Normalised knowledge gain in sessions",
                "unit": "g",
                "means_of_verification": "Pre/post test",
            },
            {
                "level": "output",
                "statement": "Participants reached in sessions",
                "unit": "people",
                "means_of_verification": "Attendance sheets",
            },
        ],
        ["Schools grant time; a doctor or ANM co-delivers each session"],
    ),
    "other": TocExample(
        ["The community problem you named is reduced"],
        [
            {"level": "goal", "statement": "[Long-term change you want]", "unit": ""},
            {"level": "outcome", "statement": "[Change in behaviour or condition]", "unit": ""},
            {"level": "output", "statement": "[What your activities deliver]", "unit": ""},
        ],
        ["[What must hold true outside your control]"],
    ),
}
