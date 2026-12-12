"""Records: the pydantic models every data class of the repo is built on.

A `Record` is immutable and hashable; a `MutableRecord` changes in place. Both check their fields' types on
creation (strictly: no coercion, so a list is not a tuple and "3" is not 3) and refuse unknown fields. A
`MutableRecord` checks each assignment the same way. A field of a type pydantic does not know (a process, a
lock) needs `model_config = ConfigDict(arbitrary_types_allowed=True)` on its class, which is then checked
with isinstance.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Record(BaseModel):
    """An immutable, hashable record: fields are checked on creation, unknown fields are refused."""

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class MutableRecord(BaseModel):
    """A record whose fields change: every assignment is checked as creation is."""

    model_config = ConfigDict(extra="forbid", strict=True, validate_assignment=True)
