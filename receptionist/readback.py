"""What the assistant must read back before a booking is saved: the full date, the time with its time zone
(the business's, and the caller's when it differs) and the email spelled out letter by letter."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .scheduling import spoken

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)+")
_SAID = {".": "dot", "@": "at", "-": "dash", "_": "underscore", "+": "plus"}
# Short, spoken names for the zones this is sold into; anything else falls back to the tz database.
_NAMES = {"Europe/London": "UK time", "Asia/Dubai": "Dubai time"}
_ABBR = {"Asia/Dubai": "GST"}  # the tz database only says "+04" for Dubai


def valid_email(text: str) -> bool:
    return EMAIL_RE.fullmatch(text or "") is not None


def spell_email(email: str) -> str:
    """sam.lee@example.com -> 's a m dot l e e at e x a m p l e dot c o m' (digits as digits)."""
    return " ".join(_SAID.get(ch, ch.lower()) for ch in email)


def load_zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError(name) from None


def zone_label(dt: datetime) -> str:
    """'UK time (GMT)', 'UK time (BST)', 'Dubai time (GST)'."""
    key = getattr(dt.tzinfo, "key", "UTC")
    abbr = _ABBR.get(key) or dt.tzname() or "UTC"
    if abbr[0] in "+-":
        abbr = "UTC" + abbr
    return f"{_NAMES.get(key) or key.split('/')[-1].replace('_', ' ') + ' time'} ({abbr})"


def clock(dt: datetime) -> str:
    return spoken(dt).split(" at ")[1]


def time_phrase(start: datetime, caller_tz: Optional[ZoneInfo]) -> str:
    """'2:30pm UK time (GMT), which is 6:30pm Dubai time (GST) for you'."""
    text = f"{clock(start)} {zone_label(start)}"
    if caller_tz is None or start.astimezone(caller_tz).utcoffset() == start.utcoffset():
        return text
    theirs = start.astimezone(caller_tz)
    day = "" if theirs.date() == start.date() else f" on {theirs:%A} {theirs.day} {theirs:%B}"
    return f"{text}, which is {clock(theirs)} {zone_label(theirs)}{day} for you"


def read_back(name: str, phone: str, email: str, start: datetime, caller_tz: Optional[ZoneInfo]) -> str:
    """The full script handed to the model. Nothing is saved until the caller says yes to all of it."""
    zone_note = ("" if caller_tz else " The caller's own time zone is not known: if they may be in a different "
                 "one, ask, and call this tool again with caller_timezone (for example Asia/Dubai).")
    return (f"NOT BOOKED YET. Read this back to the caller and wait for a clear yes. "
            f"Name: {name}. Date: {start:%A} {start.day} {start:%B %Y}. "
            f"Time: {time_phrase(start, caller_tz)}. Phone: {phone}. "
            f"Email, letter by letter: {spell_email(email)}.{zone_note} "
            f"If the caller says yes, call book_appointment again with exactly the same details and confirmed true. "
            f"If they correct anything, use the correction and read it all back again.")
