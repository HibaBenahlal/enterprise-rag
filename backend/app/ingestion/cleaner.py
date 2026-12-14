"""Text cleaning that preserves document structure (headings, sections)."""
import re

_PAGE_FOOTER = re.compile(r"^\s*(Page\s*\d+.*|\d+\s*/\s*\d+.*|Atlas Technologies.*)$", re.I)
_MULTI_BLANK = re.compile(r"\n{3,}")
_SPACES = re.compile(r"[ \t]{2,}")


def clean_text(raw: str) -> str:
    lines = []
    for line in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if _PAGE_FOOTER.match(line.strip()) and len(line.strip()) < 80:
            continue
        lines.append(_SPACES.sub(" ", line).rstrip())
    text = "\n".join(lines)
    text = _MULTI_BLANK.sub("\n\n", text)
    return text.strip()


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()
