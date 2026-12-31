from pydantic import BaseModel, Field


class ResearchTask(BaseModel):
    task_id: int = Field(description="Unique task number")
    topic: str = Field(description="The topic to investigate")
    search_query: str = Field(description="A focused web search query")
    objective: str = Field(description="What this task should find out")


class ResearchPlan(BaseModel):
    question: str = Field(description="The user's research question")
    tasks: list[ResearchTask] = Field(
        min_length=2,
        max_length=3,
        description="Two or three focused research tasks",
    )


class ResearchSource(BaseModel):
    title: str = Field(description="The source title")
    url: str = Field(description="The source URL")


class ResearchFinding(BaseModel):
    task_id: int = Field(description="The researched task number")
    summary: str = Field(description="The research summary")
    sources: list[ResearchSource] = Field(
        description="Sources cited in the web research response"
    )