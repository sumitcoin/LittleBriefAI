"""Input and output contracts for the content workflow."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
AgeBand = Literal["8-10", "11-13"]


class ContentContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    age_band: AgeBand
    topic: Text


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Text
    text: Text


class GenerationInput(ContentContext):
    sources: list[Source] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_unique_source_ids(self) -> Self:
        if len({source.id for source in self.sources}) != len(self.sources):
            raise ValueError("Source IDs must be unique")
        return self


class Review(ContentContext):
    status: Literal["needs_review"]
    reason: Text


class Quiz(ContentContext):
    status: Literal["draft"]
    question: Text
    options: list[Text] = Field(min_length=3, max_length=4)
    answer: Text
    explanation: Text

    @model_validator(mode="after")
    def check_options(self) -> Self:
        if len({option.casefold() for option in self.options}) != len(self.options):
            raise ValueError("Quiz options must be distinct")
        if self.answer not in self.options:
            raise ValueError("Quiz answer must match an option exactly")
        return self


class Story(ContentContext):
    status: Literal["draft"]
    title: Text
    story: Text


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: Text
    source_ids: list[Text] = Field(min_length=1)


class Fact(ContentContext):
    status: Literal["draft"]
    title: Text
    explanation: Text
    claims: list[Claim] = Field(min_length=1)
