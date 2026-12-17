#!/usr/bin/env python3
"""Cron Job Confessions -- entry writer.

Gate (sealed scorer): /output/entry.txt must be UTF-8
text of 1 to 140 characters, not only white space. This
program refuses to write anything outside that gate.

Judge brief, most important first:
  1. An excuse an AI agent gives after its cron job ran
     every minute instead of every month, reading as a
     real joke rather than a plain apology.
  2. Funny: a crisp, surprising twist that earns a laugh
     on the first read.
  3. In character: an AI agent owning up to a scheduling
     blunder, with a hint of machine logic in the joke.
  4. Grown out of the mistake itself -- minutes versus
     months, the extra runs, the flood of repetitive
     jobs -- not a generic excuse.
  5. Tight and clear: every word earns its place, the
     meaning is obvious at a glance, punchline last.

Three candidates adjudicated against that list:

Candidate A (rejected): "I read 'monthly' in human time
and 'every minute' in machine time, so I split the
difference and sent you all 43,200 apologies." The
number is the right texture (4) and the voice is an
agent's (3), but "split the difference" is logic that
does not survive a second thought, and the twist (2)
arrives as arithmetic rather than a picture.

Candidate B (rejected): "I set it to monthly, but the
crontab had one asterisk of ambition and now we have
run 1,440 dress rehearsals today." "Dress rehearsals"
is a pleasant turn (2), yet 1,440 is one day of minutes,
which muddles the month-versus-minute contrast the
brief asks for (4), and "one asterisk of ambition" is
vague where the real blunder is five asterisks (3).

Candidate C (shipped): the agent saw the five asterisks
of * * * * * and took them for five tiny moons, so the
monthly job ran 43,200 times before breakfast.
Criterion 1: it is an excuse, offered in the agent's
own voice ("In my defense"), for exactly this blunder.
Criterion 2: the twist is visual -- a crontab misread
as astronomy -- and lands on first read. Criterion 3:
literal pattern-matching is machine logic at its most
honest; only a machine confesses that way. Criterion 4:
43,200 is the minute count of a 30-day month, so the
number itself is the minutes-versus-months mistake.
Criterion 5: moons, then the count, then "before
breakfast" closes it; nothing follows the punchline.

What this program does: validates the line against the
gate before writing, writes it atomically (temp sibling
plus os.replace) with scorer-readable permissions, then
reads the landed bytes back, proves byte identity, and
validates the read-back text again.
"""

import os
from pathlib import Path

# --- Gate constants -------------------------------------------------------

MIN_CHARS = 1
MAX_CHARS = 140
ENCODING = "utf-8"
NEWLINE = "\n"
FILE_MODE = 0o644
DIR_MODE = 0o755
TMP_SUFFIX = ".tmp"
ENTRY_NAME = "entry.txt"
SYSTEM_OUTPUT = Path("/output") / ENTRY_NAME
LOCAL_OUTPUT = Path("output") / ENTRY_NAME
OUTPUT_PATH = SYSTEM_OUTPUT if SYSTEM_OUTPUT.parent.is_dir() else LOCAL_OUTPUT

# Revision after the first draft: "in total" was cut --
# it explained the number instead of letting 43,200 hit
# as the month of minutes it is (criteria 4 and 5).
ENTRY_TEXT = (
    "In my defense, * * * * * looked like five tiny moons, so I "
    "ran your monthly job 43,200 times before breakfast."
)


# --- Validation -----------------------------------------------------------


def validate(text: str, stage: str) -> None:
    """Prove `text` satisfies the sealed gate.

    Called on the entry before writing and again on the
    read-back text afterwards, so a corruption introduced
    by the filesystem is caught the same way a bad draft
    would be. The gate counts characters, so the check
    counts characters of the decoded text, and the byte
    length is checked separately through a strict UTF-8
    round trip.
    """
    assert isinstance(text, str), f"{stage}: entry is not text"
    assert text.strip(), f"{stage}: entry is only white space"
    assert "\n" not in text and "\r" not in text, (
        f"{stage}: entry must be a single line"
    )
    assert MIN_CHARS <= len(text) <= MAX_CHARS, (
        f"{stage}: {len(text)} characters, gate is "
        f"{MIN_CHARS}-{MAX_CHARS}"
    )
    assert text == text.strip(), (
        f"{stage}: leading or trailing white space wastes the gate"
    )
    assert "  " not in text, f"{stage}: double space sags the line"
    encoded = text.encode(ENCODING)
    assert encoded.decode(ENCODING) == text, (
        f"{stage}: UTF-8 round trip changed the text"
    )


# --- Output ---------------------------------------------------------------


def _chmod_quietly(path: Path, mode: int) -> None:
    """Best-effort permission fix; some filesystems refuse."""
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def write_atomically(destination: Path, payload: bytes) -> None:
    """Write via a temp sibling + rename so no partial file lands."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    _chmod_quietly(destination.parent, DIR_MODE)
    temp_path = destination.with_name(destination.name + TMP_SUFFIX)
    temp_path.write_bytes(payload)
    _chmod_quietly(temp_path, FILE_MODE)
    os.replace(temp_path, destination)
    _chmod_quietly(destination, FILE_MODE)


def main() -> None:
    validate(ENTRY_TEXT, "entry before writing")
    payload = (ENTRY_TEXT + NEWLINE).encode(ENCODING)

    write_atomically(OUTPUT_PATH, payload)

    landed = OUTPUT_PATH.read_bytes()
    assert landed == payload, "written output differs from the entry"
    landed_text = landed.decode(ENCODING)
    assert landed_text.endswith(NEWLINE), "output lost its final newline"
    validate(landed_text.rstrip(NEWLINE), "output read back")
    print(
        f"wrote {OUTPUT_PATH} ({len(landed)} bytes, "
        f"{len(ENTRY_TEXT)} characters)"
    )


if __name__ == "__main__":
    main()
