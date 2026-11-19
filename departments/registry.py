DEPARTMENTS = [
    {
        "id": "central_brain",
        "name": "Central Brain & Personal Memory",
        "description": "Personal context, memory and intelligence coordination."
    },
    {
        "id": "global_intelligence",
        "name": "Global Intelligence & Technology Radar",
        "description": "Technology, geopolitics and emergency intelligence."
    },
    {
        "id": "newspaper",
        "name": "Newspaper & Current Affairs Intelligence",
        "description": "News analysis, background and UPSC connections."
    },
    {
        "id": "upsc",
        "name": "UPSC & Personal Learning Mentor",
        "description": "UPSC preparation, teaching, practice and revision."
    },
    {
        "id": "progress",
        "name": "Progress Analytics & Personal Growth",
        "description": "Learning records, performance and personal progress."
    },
    {
        "id": "career",
        "name": "Career Guidance & Job Intelligence",
        "description": "Career research, skills and professional development."
    },
    {
        "id": "languages",
        "name": "English, Hindi & Communication Coaches",
        "description": "Language learning and communication practice."
    },
    {
        "id": "f9",
        "name": "F9 Business & Project Management",
        "description": "Business operations and project management."
    },
    {
        "id": "ngo",
        "name": "Vizag Volunteers & NGO Management",
        "description": "NGO projects, volunteering and CSR management."
    },
    {
        "id": "finance",
        "name": "Investment & Financial Research",
        "description": "Financial education and investment research."
    },
    {
        "id": "creative",
        "name": "Creative Studio",
        "description": "Design, content and creative production."
    },
    {
        "id": "daily_life",
        "name": "Daily Life & Personal Assistant",
        "description": "Tasks, reminders, habits and daily planning."
    },
    {
        "id": "voice",
        "name": "Voice & Cross-Platform Control",
        "description": "Voice and multi-device interaction."
    },
    {
        "id": "security",
        "name": "Security, Privacy & Approval Management",
        "description": "Permissions, approvals and audit management."
    }
]


def get_all_departments():
    return DEPARTMENTS


def get_department(department_id):
    for department in DEPARTMENTS:
        if department["id"] == department_id:
            return department
    return None
