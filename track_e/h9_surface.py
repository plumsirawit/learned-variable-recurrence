"""Additional replay planning for byte-bound geometry originals. Never a role grant."""

import re
from .admission import screened
from .original_offer import clean_checked_original


def needs_operator_replay(state, prompt, body):
    """Call only after an authenticated span join. Leave ambiguous pipes held."""
    if state != "hold_pipe" or not all(isinstance(x, str) for x in (prompt, body)):
        return False
    text = prompt + body
    if screened(prompt) and screened(body):
        return False
    if not re.search(r"(?<=\s)(?:<\||\|>)(?=\s)", text):
        return False
    # Fail closed on marker pairs even across a line or prompt boundary.
    if re.search(r"<\|.*\|>", text, re.S):
        return False
    for part in (prompt, body):
        stripped = re.sub(r"(?<=\s)(?:<\||\|>)(?=\s)", " ", part)
        if not screened(stripped) or not clean_checked_original(part):
            return False
    return True
