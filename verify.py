import re
from answer import Answer

number = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
date = re.compile(r"\d{4}-\d{2}(?:-\d{2})?")
iso_day = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def verify(question: str, text: str, rows: list[dict] | None, tool_calls: int, chart: str = "", error: str | None = None) -> Answer:
    text = (text or "").strip()
    allowed = numbers_in(question)
    for row in rows or []:
        allowed |= numbers_in(str(row["label"]))
        if isinstance(row["value"], float):
            allowed.add(abs(row["value"]))
    unsupported = [n for n in tokens(text) if not supported(to_number(n), allowed)]

    if not rows:
        if unsupported or not text or text.startswith("{"):
            text = "The weather could not be fetched."
            if error:
                text += f" Last error: {error}"
        return Answer(question=question, answered=False, tool_calls=tool_calls, unsupported_numbers=unsupported,
                      explanation=text)
    if len(text) < 20:
        text = "Fetched weather: " + "; ".join(f"{row['label']}: {row['value']}" for row in rows[:10])
    return Answer(question=question, answered=True, rows=rows, explanation=text, tool_calls=tool_calls,
                  unsupported_numbers=unsupported, chart=chart)


def tokens(text: str) -> list[str]:
    return number.findall(date.sub(" ", text))


def numbers_in(text: str) -> set[float]:
    found = {to_number(n) for n in tokens(text)}
    for year, month, day in iso_day.findall(text):
        found.update({float(year), float(month), float(day)})
    return found


def to_number(text: str) -> float:
    return abs(float(text.replace(",", "")))


def supported(value: float, allowed: set[float]) -> bool:
    return any(abs(value - known) <= max(0.01, 0.005 * known) for known in allowed)
