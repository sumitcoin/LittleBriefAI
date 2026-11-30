"""Input and output contracts for the content workflow."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


# Pydantic models work like DTOs with validation rules. Annotated adds validation metadata
# to a Python type, similar in purpose to using @NotBlank on a Java String.
# Literal lists the exact values Pydantic accepts, similar to a small enum of wire values.
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
AgeBand = Literal["8-10", "11-13"]


class ContentContext(BaseModel):
    # Reject misspelled or unexpected JSON fields instead of silently discarding them.
    model_config = ConfigDict(extra="forbid")

    age_band: AgeBand
    topic: Text


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Text
    text: Text


class GenerationInput(ContentContext):
    # default_factory creates a fresh empty list for each request that omits sources.
    sources: list[Source] = Field(default_factory=list)

    # This decorator runs after field parsing, like a validation rule spanning several fields.
    # self acts like Java's this. Self means the return type is the same model class.
    @model_validator(mode="after")
    def check_unique_source_ids(self) -> Self:
        # A set comprehension collects unique IDs, like mapping a Java stream into a Set.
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
        # Compare case-insensitively for duplicates, then require the answer to match an option verbatim.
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
