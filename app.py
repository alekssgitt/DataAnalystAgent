
from pathlib import Path

import flet as ft

from agent import run_request


def main(page: ft.Page):
    page.title = "Weather Agent"
    page.padding = 24
    page.scroll = ft.ScrollMode.AUTO

    question = ft.TextField(label="Question", expand=True)
    status = ft.Text(color=ft.Colors.GREY)
    explanation = ft.Text(selectable=True)
    result = ft.Text(selectable=True, font_family="monospace")
    chart = ft.Image(src=b"", width=720, visible=False)

    async def ask(event):
        if not question.value.strip():
            return
        ask_button.disabled = True
        status.value = "Working..."
        explanation.value, result.value, chart.visible = "", "", False
        page.update()
        try:
            answer = await run_request(question.value)
            explanation.value = answer.explanation
            if answer.unsupported_numbers:
                explanation.value += f"\n\nNot in the fetched weather: {', '.join(answer.unsupported_numbers)}"
            result.value = "\n".join(f"{row.label}: {row.value}" for row in answer.rows)
            if answer.chart:
                chart.src = Path(answer.chart).read_bytes()
                chart.visible = True
            status.value = f"{answer.tool_calls} tool calls" + ("" if answer.answered else " - not answered")
        except Exception as error:
            status.value = f"Error: {error}"
        ask_button.disabled = False
        page.update()

    ask_button = ft.Button("Ask", on_click=ask)
    question.on_submit = ask
    page.add(ft.Row([question, ask_button]), status, explanation, result, chart)


if __name__ == "__main__":
    ft.run(main)
