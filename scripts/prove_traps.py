"""Prove the trap tests notice: break each guard on purpose (in a throwaway copy) and check a test fails.

  python scripts/prove_traps.py

The working tree is never touched. Exit code 1 if any broken guard still passes the trap tests.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (trap, what is broken, file, text to find, text to put instead)
BREAKS = [
    ("T1", "save without the read-back", "receptionist/tools.py",
     'if not (args.get("confirmed") is True and self._read_back.get(call.get("id")) == details):', "if False:"),
    ("T1", "email no longer spelled out", "receptionist/readback.py",
     "Email, letter by letter: {spell_email(email)}.", "Email: {email}."),
    ("T1", "time read back without its time zone", "receptionist/readback.py",
     'text = f"{clock(start)} {zone_label(start)}"', 'text = f"{clock(start)}"'),
    ("T2", "'next Friday' treated as 'this Friday'", "receptionist/scheduling.py",
     "return this_week + timedelta(days=7)", "return this_week"),
    ("T2", "dates taken from the server clock, not the business's", "receptionist/scheduling.py",
     ".astimezone(self.tz)", '.astimezone(ZoneInfo("UTC"))'),
    ("T3", "a write with no event id still counts as booked", "receptionist/tools.py",
     'raise CalendarError("the calendar returned no event id")', "pass"),
    ("T3", "a failed write still says 'Booked.'", "receptionist/tools.py",
     'return (f"I could not save this booking:', 'return (f"Booked. I could not save this booking:'),
    ("T4", "AI answer no longer required every time", "receptionist/agent.py",
     "every single time, even if they ask again", "once"),
    ("T5", "outbound switch always on", "receptionist/outbound.py",
     'return (env if env is not None else os.environ).get("ALLOW_OUTBOUND_CALLS", "") == "1"', "return True"),
    ("T5", "the Retell client stops checking for outbound calls", "receptionist/retell_api.py",
     "check_request(method, path)  #", "pass  #"),
    ("T6", "event id no longer quoted in the log", "receptionist/tools.py",
     'f"calendar event id {booking.event_id}")', '"calendar event saved")'),
]


def main() -> int:
    survived = 0
    for trap, what, rel, old, new in BREAKS:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "repo"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", ".venv", "media", "__pycache__", ".pytest_cache"))
            target = copy / rel
            text = target.read_text()
            if old not in text:
                print(f"{trap}  CANNOT BREAK ({what}): text not found in {rel}")
                survived += 1
                continue
            target.write_text(text.replace(old, new, 1))
            run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_trap_booking.py"],
                                 cwd=copy, capture_output=True, text=True)
            failed = re.findall(r"^FAILED tests/\S+::(\S+)", run.stdout, re.M)
            if run.returncode == 0:
                survived += 1
                print(f"{trap}  NOT NOTICED  {what}")
            else:
                print(f"{trap}  caught by {len(failed)} test(s)  {what}  [{failed[0]}]")
    print("all broken guards were caught" if not survived else f"{survived} broken guard(s) got through")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
