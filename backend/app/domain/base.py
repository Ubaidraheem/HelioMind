"""Shared input types; physical limits are separate from example defaults."""

from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NonNegative = Annotated[float, Field(ge=0, strict=True, allow_inf_nan=False)]
Positive = Annotated[float, Field(gt=0, strict=True, allow_inf_nan=False)]
Fraction = Annotated[float, Field(ge=0, le=1, strict=True, allow_inf_nan=False)]
Percentage = Annotated[float, Field(ge=0, le=100, strict=True, allow_inf_nan=False)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Identifier = Annotated[
    str,
    StringConstraints(min_length=1, max_length=80, pattern=r"^[a-z][a-z0-9_-]*$"),
]


class DomainModel(BaseModel):
    """Use validated copies for edits; nested tuples prevent preset mutation leaks."""

    model_config = ConfigDict(
        extra="forbid", frozen=True, validate_default=True, allow_inf_nan=False
    )

    def with_updates(self, **changes: object) -> Self:
        data = self.model_dump()
        data.update(changes)
        return type(self).model_validate(data)
