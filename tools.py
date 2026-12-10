from dataclasses import dataclass
from pydantic_ai import Agent, RunContext
from chart import save_line
from run_log import RunLog
from weather import fetch_weather, measures


@dataclass
class WeatherRun:
    rows: list[dict] | None = None
    chart: str = ""
    error: str | None = None
    tool_calls: int = 0


class Tools:
    def __init__(self, log: RunLog):
        self.log = log

    def register(self, agent: Agent) -> None:
        agent.tool(sequential=True, retries=1)(self.get_weather)
        agent.tool(sequential=True, retries=1)(self.make_chart)

    def get_weather(self, ctx: RunContext[WeatherRun], city: str, country: str, start_date: str, end_date: str) -> dict:
        """Fetch daily weather for one city. country is the country name. Dates are YYYY-MM-DD, at most 31 days."""
        output = fetch_weather(city, country, start_date, end_date)
        self.remember(ctx.deps, "get_weather",
                      {"city": city, "country": country, "start_date": start_date, "end_date": end_date}, output)
        if "rows" in output:
            ctx.deps.rows = output["rows"]
        return output

    def make_chart(self, ctx: RunContext[WeatherRun], measure: str) -> dict:
        """Draw a line chart of weather already fetched. measure is temp_max, temp_min, or precipitation."""
        if measure not in measures:
            output = {"error": "measure must be temp_max, temp_min, or precipitation."}
        elif not ctx.deps.rows:
            output = {"error": "Fetch the weather before drawing a chart."}
        else:
            series = [(row["label"].rsplit(" ", 1)[0], row["value"]) for row in ctx.deps.rows
                      if row["label"].endswith(" " + measure) and isinstance(row["value"], float)]
            if len(series) < 2:
                output = {"error": "At least two days are needed for a chart."}
            else:
                labels, values = zip(*series)
                output = {"chart": save_line(list(labels), list(values), measure), "measure": measure}
                ctx.deps.chart = output["chart"]
        self.remember(ctx.deps, "make_chart", {"measure": measure}, output)
        return output

    def remember(self, run: WeatherRun, name: str, args: dict, output: dict) -> None:
        run.tool_calls += 1
        if "error" in output:
            run.error = output["error"]
        self.log.event("tool", tool=name, args=args, ok="error" not in output, output=output)
