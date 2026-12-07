import pandas as pd
from langchain_core.messages import SystemMessage


class ReactPrompt:
    def __init__(self, text: str):
        self.text = text

    @classmethod
    def for_table(cls, df: pd.DataFrame) -> "ReactPrompt":
        columns = ", ".join(f"{name} ({dtype})" for name, dtype in df.dtypes.items())
        group = group_column(df)
        value = next((name for name in df.columns if pd.api.types.is_numeric_dtype(df[name])), None)
        examples = ""
        if group and value:
            examples = f"""
Examples for this table:
result = df.groupby("{group}")["{value}"].sum()
result = df.groupby("{group}")["{value}"].sum().idxmax()
result = df["{value}"].isna().sum()
"""
        elif value:
            examples = f'\nExample: result = df["{value}"].sum()\n'
        text = f"""You are a data analyst. Answer the user's question about one dataset. Work in ReAct steps.

Thought: decide what you need to know about the data.
Action: call inspect_csv first to see missing values and sample rows.
The columns are: {columns}.
Thought: plan one pandas computation that answers the question.
Action: call execute_code with Python code. `df` is the dataset and `pd` is pandas.
The code must assign the answer to `result`. Use only the columns listed above.
{examples}
Do not import anything, do not print, and do not read or write files.
Observation: read the result. If it is an error, fix the code and call execute_code again.
Answer: explain the result in a few sentences. Use only numbers that appear in the result.
Do not invent numbers or percentages.

If the dataset does not contain what the question needs, do not guess. Say which column or value is missing."""
        return cls(text)

    def message(self) -> SystemMessage:
        return SystemMessage(self.text)


def group_column(df: pd.DataFrame) -> str | None:
    text = [name for name in df.columns if not pd.api.types.is_numeric_dtype(df[name])]
    labels = [name for name in text if not looks_like_dates(df[name])]
    return (labels or text or [None])[0]


def looks_like_dates(values: pd.Series) -> bool:
    sample = values.dropna().astype(str).head(5)
    return bool(len(sample)) and bool(sample.str.match(r"\d{4}-\d{2}").all())
