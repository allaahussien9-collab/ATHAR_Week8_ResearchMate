import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from agents import Agent, Runner


load_dotenv(Path(__file__).parent / ".env")


async def main():
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key or api_key == "your_key_here":
        print("Please add your API key to the .env file.")
        return

    agent = Agent(
        name="ResearchMate Test",
        instructions="Explain concepts simply in Egyptian Arabic.",
        model="gpt-4.1-mini",
    )

    result = await Runner.run(
        agent,
        "Explain what a research assistant does in two short sentences.",
    )

    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())