import hashlib
import ipaddress
import json
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveInt,
    model_validator,
)

Prob = Annotated[float, Field(ge=0, le=1)]
Word = Annotated[str, Field(min_length=1, max_length=128, pattern=r"\w")]
Action = Literal["keep", "flag", "quarantine", "delete"]
Mode = Literal["dry-run", "quarantine", "delete"]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)


class ASR(Schema):
    backend: Literal["whisper.cpp"]
    model: Literal["base.en", "small.en", "small", "large-v3-turbo"]
    gpu: NonNegativeInt
    gpu_required: bool
    port: PositiveInt
    reserve_mb: NonNegativeInt
    threads: PositiveInt
    vad_threshold: Prob
    speech_ms: PositiveInt
    min_logprob: Annotated[float, Field(le=0)]
    second_pass: bool
    language: Word


class Policy(Schema):
    version: str
    keywords: bool
    words: dict[Word, list[Word]]
    allow: list[Word]
    fuzzy: bool
    harm: list[Word]
    detox: bool
    thresholds: dict[str, Prob]
    actions: dict[Word, Action]
    context: Literal["off", "always", "candidates"]
    endpoint: str
    llm: str
    min_context: Prob

    @model_validator(mode="after")
    def validate_policy(self):
        if set(self.thresholds) != set(
            "toxicity severe_toxicity obscene insult identity_attack threat sexual_explicit".split()
        ):
            raise ValueError("thresholds")
        u = urlsplit(self.endpoint)
        if (
            u.scheme != "http"
            or u.hostname not in ("127.0.0.1", "::1")
            or u.username
            or u.path
            or u.query
            or u.fragment
            or "cloud" in self.llm.lower()
        ):
            raise ValueError("local Ollama only")
        return self


class Camera(Schema):
    root: str
    overrides: dict = Field(default_factory=dict)


class Web(Schema):
    bind: str
    port: PositiveInt
    auth: Literal["basic", "oidc"]
    trusted_proxy: str
    users: Annotated[list[Word], Field(min_length=1)]
    metrics: bool
    metrics_auth: bool


def merge(base, changes):
    for k, v in changes.items():
        base[k] = (
            merge(base[k], v) if isinstance(base.get(k), dict) and isinstance(v, dict) else v
        )
    return base


class Config(Schema):
    state: str
    quarantine: str
    lock: str
    cameras: Annotated[dict[str, Camera], Field(min_length=1)]
    mode: Mode
    allow_delete: bool
    daily_limit: PositiveInt
    expiry_days: NonNegativeInt
    metadata_days: PositiveInt
    lookback_hours: PositiveInt
    settle_seconds: PositiveInt
    scan_seconds: PositiveInt
    queue_limit: PositiveInt
    workers: PositiveInt
    max_seconds: Annotated[int, Field(gt=0, le=600)]
    protected: list[str]
    asr: ASR
    policy: Policy
    web: Web
    log_level: Literal["INFO", "WARNING", "DEBUG", "ERROR"]
    heartbeat_seconds: PositiveInt

    def rules(self, cam):
        return Policy.model_validate(
            merge(self.policy.model_dump(), self.cameras[cam].overrides)
        )

    @model_validator(mode="after")
    def check(self):
        ipaddress.ip_address(self.web.bind)
        ipaddress.ip_address(self.web.trusted_proxy)
        if (self.mode == "delete" or self.expiry_days) and not self.allow_delete:
            raise ValueError("allow_delete required")
        if self.metadata_days * 24 <= self.lookback_hours:
            raise ValueError("metadata must outlive discovery")
        paths = [Path(self.state), Path(self.quarantine)] + [
            Path(c.root) for c in self.cameras.values()
        ]
        for p in paths:
            if (
                not p.is_absolute()
                or p.resolve() != p
                or sum(p.is_relative_to(q) for q in paths) != 1
            ):
                raise ValueError("use distinct canonical directories")
        for cam in self.cameras:
            self.rules(cam)
        return self

    def revision(self):
        return hashlib.sha256(
            json.dumps(self.model_dump(), sort_keys=True).encode()
        ).hexdigest()[:16]


def read(path):
    return Config.model_validate(yaml.safe_load(Path(path).read_text()))
