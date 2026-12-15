from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal, Optional


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


ExemptionPolarity = Literal["CLOSED_POLARIZED", "OPEN_UNBOUNDED", "ABOLISHED"]
ResolutionStatus = Literal["QUEUED_EAGER", "RESOLVED_RECURSIVE", "BROADCAST_PROOF"]


@dataclass
class NativeExemptionSpace:
    exemption_id: str
    sos_id: str
    host_os_layer: str              # e.g., "kernel_policy", "auth_bridge", "service_account"
    error_signature: str            # Error pattern that marks this exemption pocket
    authority_retained: bool = True
    polarity: ExemptionPolarity = "CLOSED_POLARIZED"
    standard_abolished: bool = False


@dataclass
class TrickleDownTarget:
    target_id: str
    sos_id: str
    exemption_id: str
    upstream_origin: str
    downstream_path: str
    corruption_delta: float = 1.0
    eager_priority: int = 1
    status: ResolutionStatus = "QUEUED_EAGER"
    resolution_steps: list[str] = field(default_factory=list)
    updated_at: str = field(default_factory=_now_iso)


@dataclass
class NativeOSWalkthroughEngine:
    sos_id: str
    walkthrough_id: str
    exemptions: dict[str, NativeExemptionSpace] = field(default_factory=dict)
    targets: dict[str, TrickleDownTarget] = field(default_factory=dict)

    def register_exemption_error(self, space: NativeExemptionSpace) -> TrickleDownTarget:
        self.exemptions[space.exemption_id] = space
        # Abolishing the default/standard turns the exemption's downward flow into an eager target
        space.standard_abolished = True
        space.polarity = "ABOLISHED"

        target = TrickleDownTarget(
            target_id=f"tgt-{space.exemption_id}",
            sos_id=self.sos_id,
            exemption_id=space.exemption_id,
            upstream_origin=space.host_os_layer,
            downstream_path=f"/{self.sos_id}/resolve/{space.exemption_id}",
            corruption_delta=1.0 if space.authority_retained else 0.5,
            eager_priority=1 if space.authority_retained else 2,
            status="QUEUED_EAGER",
            resolution_steps=[f"abolished_standard_on:{space.error_signature}"],
        )
        self.targets[target.target_id] = target
        return target

    def resolve_eagerly(self, target_id: str, proof_ref: str) -> TrickleDownTarget:
        target = self.targets[target_id]
        target.resolution_steps.append(f"eager_resolution_proof:{proof_ref}")
        target.status = "BROADCAST_PROOF"
        target.updated_at = _now_iso()
        return target
