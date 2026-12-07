from pydantic import BaseModel, ConfigDict


class ResultRow(BaseModel):
    label: str
    value: float | str | None


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str
    answered: bool
    rows: list[ResultRow] = []
    explanation: str
    unsupported_numbers: list[str] = []
    chart: str = ""
    tool_calls: int = 0
