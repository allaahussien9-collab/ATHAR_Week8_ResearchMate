import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from agents import Agent, Runner, SQLiteSession

from schemas import ResearchPlan
from session_store import create_session


load_dotenv(Path(__file__).parent / ".env")


planner_agent = Agent(
    name="Research Planner",
    instructions=(
        "You are a research planner. "
        "Break the user's latest research request into 2 or 3 focused, "
        "non-overlapping web research tasks. "
        "If the request is a follow-up, use relevant conversation history "
        "to understand its subject and scope. "
        "Put a complete, standalone research question in the question field. "
        "Give each task a unique number starting from 1, "
        "a topic, a specific search query, and a clear objective. "
        "Write the plan in English. "
        "Do not answer the question or invent research findings. "
        "Earlier plans are context, not verified research evidence."
    ),
    model="gpt-4.1-mini",
    output_type=ResearchPlan,
)


async def create_research_plan(
    question: str,
    session: SQLiteSession | None = None,
) -> ResearchPlan:
    question = question.strip()

    if not 10 <= len(question) <= 2000:
        raise ValueError(
            "Research question must contain 10 to 2000 characters."
        )

    result = await Runner.run(
        planner_agent,
        question,
        session=session,
    )

    return result.final_output


async def main():
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key or api_key == "your_key_here":
        print("Please add your API key to the .env file.")
        return

    session = create_session()
    question = "How do AI agents help software development?"

    plan = await create_research_plan(
        question,
        session=session,
    )

    print(plan.model_dump_json(indent=2))
    print(f"\nSession ID: {session.session_id}")

    history = await session.get_items()
    print(f"Saved history items: {len(history)}")


if __name__ == "__main__":
    asyncio.run(main())