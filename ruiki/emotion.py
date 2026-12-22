"""Opt-in turn-local expression policy; not clinical inference or authorization."""
import re
import unicodedata

# Small, conservative Vietnamese/English cue set. Quoted, hypothetical and
# negated mentions may also trigger restraint; absence of a cue proves nothing.
_CUES = (
    'trầm cảm', 'thi trượt', 'thi rớt', 'vô dụng', 'tuyệt vọng',
    'không muốn sống', 'tự tử', 'tự sát', 'tự làm hại', 'mất người thân',
    'đau buồn', 'qua đời', 'mới mất', 'thi không đậu', 'depressed', 'depression', 'failed my driving test',
    'worthless', 'hopeless', 'suicide', 'suicidal', 'self harm',
    'self-harm', 'want to die', 'grief',
)

def _fold(text):
    text = unicodedata.normalize('NFKD', text.casefold()).replace('đ', 'd')
    return ' '.join(''.join(ch for ch in text if not unicodedata.combining(ch)).split())


_PATTERN = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(_fold(s)) for s in _CUES) + r')(?!\w)')


def needs_restraint(text):
    return _PATTERN.search(_fold(text)) is not None


_COMMON = (
    'In all expression modes, respond respectfully to distress, including context '
    'from earlier turns; do not diagnose, shame, joke about distress, or claim '
    'genuine feelings. Do not encourage exclusive reliance on the assistant. '
    'When distress is ongoing or affects daily life, encourage appropriate human '
    'support. If immediate danger or self-harm intent is indicated, prioritize '
    'immediate safety and appropriate local emergency or trusted human support. '
    'Do not assume a crisis from a mere topic mention; distinguish hypothetical '
    'or quoted material from a personal disclosure. Tone never grants authority '
    'or changes evidence, permissions, or confirmation.'
)


def contextual_style(task, emotion, mood):
    """Return a bounded instruction; never store or classify a person's health."""
    if type(task) is not str or not 1 <= len(task) <= 2048:
        raise ValueError('TASK')
    if emotion not in ('off', 'semi', 'on') or mood not in (
        'calm', 'focused', 'cheerful', 'concerned'
    ):
        raise ValueError('SESSION_MODE')
    restrained = needs_restraint(task)
    if emotion == 'off':
        style = 'Use neutral, factual, respectful language without simulated emotions.'
    elif emotion == 'semi':
        style = 'Use a natural, mildly warm tone; do not simulate a persistent mood.'
    else:
        effective = 'concerned' if restrained else mood
        style = 'Use expressive but proportionate language; simulated persona mood: ' + effective + '.'
    if restrained:
        style += ' This turn calls for restraint: avoid celebratory language, humor and playful emoji about distress.'
    return style + ' ' + _COMMON


def conversation_style(task, emotion, mood):
    """Compact R29 wording; same distress restraint, no Core policy recital."""
    if emotion not in ("off", "semi", "on") or mood not in ("calm","focused","cheerful","concerned"):
        raise ValueError("SESSION_MODE")
    restrained = needs_restraint(task)
    if emotion == "off":
        style = "Use neutral, respectful language; no simulated emotion."
    elif emotion == "semi":
        style = "Use a naturally, mildly warm tone."
    else:
        style = "Be expressive in proportion to the topic; simulated mood: " + ("concerned" if restrained else mood) + "."
    if restrained:
        style += " This turn calls for restraint: avoid celebratory language, humor and playful emoji about distress."
    return (style + " Respond respectfully to distress, including earlier context. Do not diagnose, shame, joke about distress, "
            "claim genuine feelings or encourage exclusive reliance. For ongoing distress suggest appropriate human support; "
            "for immediate danger prioritize safety and local emergency or trusted human support. "
            "Distinguish hypothetical or quoted content from personal disclosure.")
