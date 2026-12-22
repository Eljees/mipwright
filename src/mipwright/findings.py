"""Results of checks: a named finding per problem, and a status per check.

>>> CheckResult.ok("time_bounds_present").status
'pass'
>>> r = CheckResult.failed("units_correct", "units 'K', expected 'degC'")
>>> r.status, r.messages
('fail', ("units 'K', expected 'degC'",))
"""

from dataclasses import dataclass
from typing import Literal

Status = Literal["pass", "fail", "na"]


@dataclass(frozen=True)
class CheckResult:
    """The outcome of one named check. ``na``: the check doesn't apply to this variable."""

    name: str
    status: Status
    messages: tuple[str, ...] = ()

    @classmethod
    def ok(cls, name: str) -> CheckResult:
        """The check ``name`` found nothing wrong."""
        return cls(name, "pass")

    @classmethod
    def failed(cls, name: str, *messages: str) -> CheckResult:
        """The check ``name`` failed, with one message per problem."""
        return cls(name, "fail", messages)

    @classmethod
    def not_applicable(cls, name: str, why: str) -> CheckResult:
        """The check ``name`` doesn't apply here, and ``why``."""
        return cls(name, "na", (why,))

    @classmethod
    def from_problems(cls, name: str, problems: list[str]) -> CheckResult:
        """Pass when there are no problems, fail with all of them otherwise."""
        return cls(name, "fail", tuple(problems)) if problems else cls(name, "pass")
