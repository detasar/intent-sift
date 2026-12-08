"""Policy over host-supplied observations; no language classification or authorization.

Inspection means the host should try the named source and submit a new observation.
An explicit must_wait holds the dependent action until the host clears that flag,
even when the uncertainty is resolved. Independent work can always continue.
"""

import json
from dataclasses import asdict, dataclass, field
from typing import Mapping, Optional, Tuple


IMPACTS = ("low", "medium", "high")
STRATEGIES = {
    "practical": ("context",),
    "detailed": ("context", "local"),
    "research": ("context", "local", "research"),
}


def _mapping(value, allowed, required):
    if not isinstance(value, Mapping):
        raise ValueError("expected a mapping")
    if set(value) - set(allowed) or set(required) - set(value):
        raise ValueError("unknown or missing fields")


def _text(value, name, limit=240):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("invalid " + name)
    return value


@dataclass(frozen=True)
class Observation:
    key: str
    summary: str
    impact: str
    resolution: str
    question: Optional[str] = None
    must_wait: bool = False
    material_choice: bool = True
    delegated_default: Optional[str] = None
    awaiting_reply: bool = False

    def __post_init__(self):
        _text(self.key, "key", 128)
        _text(self.summary, "summary")
        if self.impact not in IMPACTS:
            raise ValueError("invalid impact")
        if self.resolution not in ("resolved", "context", "local", "research", "user"):
            raise ValueError("invalid resolution")
        if (type(self.must_wait) is not bool or type(self.material_choice) is not bool
                or type(self.awaiting_reply) is not bool):
            raise ValueError("flags must be booleans")
        if self.awaiting_reply and self.resolution not in ("user", "resolved"):
            raise ValueError("awaiting_reply requires a user choice or explicit resolution")
        if self.question is not None:
            _text(self.question, "question")
        if self.resolution == "user" and self.question is None:
            raise ValueError("user choice requires a focused question")
        if self.delegated_default is not None:
            _text(self.delegated_default, "delegated_default")

    @classmethod
    def from_mapping(cls, value):
        _mapping(value, cls.__dataclass_fields__, ("key", "summary", "impact", "resolution"))
        return cls(**value)

    def to_json(self):
        return json.dumps(asdict(self), sort_keys=True)


@dataclass(frozen=True)
class Settings:
    visibility: str = "medium"
    ownership: Mapping[str, str] = field(default_factory=lambda: {
        "low": "agent", "medium": "agent", "high": "user"})
    strategy: str = "practical"

    def __post_init__(self):
        if not isinstance(self.visibility, str) or self.visibility not in IMPACTS or not isinstance(self.strategy, str) or self.strategy not in STRATEGIES:
            raise ValueError("invalid visibility or strategy")
        if not isinstance(self.ownership, Mapping) or set(self.ownership) != set(IMPACTS):
            raise ValueError("ownership must specify all impacts")
        if any(v not in ("agent", "user") for v in self.ownership.values()):
            raise ValueError("invalid owner")
        # Detach from caller mutations. Evaluation never modifies this mapping.
        object.__setattr__(self, "ownership", dict(self.ownership))

    @classmethod
    def from_mapping(cls, value):
        _mapping(value, cls.__dataclass_fields__, ())
        return cls(**value)

    def to_json(self):
        return json.dumps(asdict(self), sort_keys=True)


@dataclass(frozen=True)
class Decision:
    key: str
    disposition: str
    dependent_action: str
    visible: bool
    reason: str
    question: Optional[str] = None
    assumption: Optional[str] = None


@dataclass(frozen=True)
class Checkpoint:
    decisions: Tuple[Decision, ...]
    selected_question: Optional[str]
    independent_work: str = "proceed"
    grants_authorization: bool = False

    def to_json(self):
        return json.dumps(asdict(self), sort_keys=True)


def evaluate(observations, settings=None):
    """Select at most one question, by descending impact then stable key.

    Visibility never suppresses needed questions. Ownership permits an assumption
    only with an explicit delegated default supplied from actual user settings by
    the trusted host. Missing defaults never get invented. Model text is not a
    source of user delegation or authorization.
    A question is requested even below the visibility threshold if needed.
    'proceed' only describes this ambiguity; external authorization is separate.
    """
    settings = Settings() if settings is None else settings
    if not isinstance(settings, Settings):
        raise ValueError("expected Settings")
    items = list(observations)
    if any(not isinstance(o, Observation) for o in items):
        raise ValueError("expected observations")
    if len({o.key for o in items}) != len(items):
        raise ValueError("duplicate observation key")
    items.sort(key=lambda o: (-IMPACTS.index(o.impact), o.key))
    decisions = []
    selected = None
    for o in items:
        question = assumption = None
        if o.resolution == "resolved":
            disposition, reason = "resolved", "known context; do not ask again"
        elif o.awaiting_reply:
            disposition, reason = "hold", "current scoped question already awaiting reply"
        elif o.resolution in STRATEGIES[settings.strategy]:
            disposition, reason = "inspect", "check " + o.resolution
        elif (settings.ownership[o.impact] == "agent" or not o.material_choice) and o.delegated_default is not None:
            disposition, reason = "assume", "explicit delegated default"
            assumption = o.delegated_default
        elif o.question is not None and selected is None:
            disposition, reason = "ask", "user input needed"
            selected, question = o.key, o.question
        else:
            disposition = "hold"
            reason = "question budget used" if o.question is not None else "host must supply a question or further evidence"
        dependent = "hold" if o.must_wait or disposition in ("ask", "hold", "inspect") else "proceed"
        decisions.append(Decision(o.key, disposition, dependent,
                                  IMPACTS.index(o.impact) >= IMPACTS.index(settings.visibility),
                                  reason, question, assumption))
    return Checkpoint(tuple(decisions), selected)
