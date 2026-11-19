"""Optional, side-effect-free routing upgrade for MY SOUL AI.

Does not access the database, network, or change the existing brain module.
"""
import re

# Weighted multiword expressions prevent accidental substring matches.
PHRASES = {
    'global_intelligence': ('artificial intelligence', 'global news', 'geopolitics', 'robotics', 'cybersecurity', 'semiconductor', 'quantum'),
    'newspaper': ('newspaper', 'current affairs', 'the hindu', 'indian express', 'editorial', 'news analysis'),
    'upsc': (
        'upsc', 'prelims', 'mains', 'csat', 'sociology',
        'ethics', 'answer writing', 'syllabus', 'mock test', 'pyq',
        'panchayat', 'panchayt', 'panchayati raj', 'panchayat raj',
        'gram sabha', 'gram panchayat', 'zilla parishad',
        'state election commission', 'indian constitution',
        'fundamental rights', 'directive principles',
        'polity', 'parliament', 'lok sabha', 'rajya sabha',
        'constitutional amendment', 'indian history',
        'indian geography', 'public administration'
    ),
    'progress': ('my progress', 'study hours', 'test score', 'learning progress'),
    'career': ('career', 'resume', 'job interview', 'employment'),
    'languages': ('learn english', 'learn hindi', 'grammar', 'pronunciation', 'vocabulary', 'speaking practice'),
    'f9': ('f9', 'business development', 'project management', 'digital marketing', 'client'),
    'ngo': ('vizag volunteers', 'ngo', 'volunteer', 'csr', 'blood camp', 'beach cleanup'),
    'finance': ('investment', 'stock market', 'shares', 'financial statement', 'company valuation', 'personal finance', 'mutual fund'),
    'creative': ('poster', 'certificate', 'social media caption', 'presentation', 'image generation'),
    'daily_life': ('daily plan', 'reminder', 'habit', 'schedule', 'personal task'),
    'voice': ('voice assistant', 'speech to text', 'text to speech', 'voice interaction'),
    'security': ('security', 'privacy', 'permission', 'approval', 'audit log', 'access control'),
}

def rank_departments(message):
    """Return department scores in deterministic descending order."""
    text = ' '.join(re.findall(r'[a-z0-9]+', message.casefold()))
    scores = {}
    for department, phrases in PHRASES.items():
        score = 0
        for phrase in phrases:
            normalized = ' '.join(re.findall(r'[a-z0-9]+', phrase.casefold()))
            if re.search(r'(?<!\w)' + re.escape(normalized) + r'(?!\w)', text):
                score += 2 if ' ' in normalized else 1
        if score:
            scores[department] = score
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))

def suggest_department(message):
    ranked = rank_departments(message)
    return ranked[0][0] if ranked else 'central_brain'
