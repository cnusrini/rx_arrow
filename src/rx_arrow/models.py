# SPDX-License-Identifier: Apache-2.0
"""Typed public results. Identifiers remain strings to preserve leading zeros."""

from pydantic import BaseModel, ConfigDict, Field


class RxConcept(BaseModel):
    """A concept and its alternative English names."""

    model_config = ConfigDict(frozen=True)
    rxcui: str
    name: str
    tty: str
    synonyms: list[str] = Field(default_factory=list)


class NdcPackage(BaseModel):
    """An RxNorm NDC association; package details may be unavailable."""

    ndc11: str
    rxcui: str
    labeler: str | None = None
    active: bool | None = None


class BundleDiff(BaseModel):
    """Identifier-level change between two releases."""

    added: list[str]
    retired: list[str]
    replacements: dict[str, list[str]]
