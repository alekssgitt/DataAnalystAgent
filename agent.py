import argparse
import asyncio
import os
from pathlib import Path

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic_ai import Agent, AgentSpec
from pydantic_ai.exceptions import UsageLimitExceeded
from pydantic_ai.usage import UsageLimits

from answer import Answer
from run_log import RunLog
from tools import Tools, WeatherRun
from verify import verify

specification = Path(__file__).with_name("agent.yaml")


async def run_request(question: str) -> Answer:
    log = RunLog(question)
    spec = AgentSpec.from_file(specification)
    log.event("prompt", text=spec.instructions)
    run = WeatherRun()
    text = ""
    try:
        agent = Agent.from_spec(spec, deps_type=WeatherRun)
        Tools(log).register(agent)
        result = await agent.run(
            question,
            deps=run,
            usage_limits=UsageLimits(request_limit=12, tool_calls_limit=6),
            timeout=180,
        )
        text = str(result.output or "")
    except UsageLimitExceeded:
        run.error = run.error or "Stopped after the tool-call limit."
    answer = verify(question, text, run.rows, run.tool_calls, run.chart, run.error)
    log.event("answer", **answer.model_dump())
    return answer


def main():
    parser = argparse.ArgumentParser(description="Ask about the weather in a city.")
    parser.add_argument("question")
    args = parser.parse_args()
    print(asyncio.run(run_request(args.question)).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
