"""The model order, step by step, through two modules of Control Before Scale.

M03 Every Order Has a Home binds the order to the exact quote edition the customer accepted.
M04 Every Handoff Has a Home carries the same order key through bookings, the pickup, the
release documents and the handoff at Houston. Every value comes from the modules' own MODEL
data; the demo only feeds M04's model order to M03 and compares what both modules hold.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from freight_order_demo.kit import Kit, load

ORG = "ORG-MODEL-RHEIN"
NAMESPACE = "PO"
PO = "PO-MODEL-8801"
QUOTE = ("Q-MODEL-2207", 1)
OWNER = "BSL-EXP-01 (MODEL)"
DEPUTY = "BSL-EXP-02 (MODEL)"
SCENARIOS = ("regular", "missing-customs-release")
RELEASES = ("customs", "line", "terminal")


@dataclass(frozen=True)
class Step:
    number: int
    stage: str
    module: str
    event: str
    status: str
    evidence: str
    owner: str = ""
    next_step: str = ""


@dataclass
class Trace:
    scenario: str
    kit: Kit
    steps: list[Step] = field(default_factory=list)
    m03_order_ref: str = ""
    m03_key: tuple[str, str, str] = ("", "", "")
    m04_key: tuple[str, str, str] = ("", "", "")
    m03_quote: tuple[str, int] | None = None
    m04_quote: tuple[str, int] | None = None
    handed_over: bool = False
    blocked_by: str = ""

    @property
    def same_reference(self) -> bool:
        return (
            self.m03_key == self.m04_key == (ORG, NAMESPACE, PO)
            and self.m03_quote == self.m04_quote == QUOTE
        )

    def add(self, **values: str) -> None:
        self.steps.append(Step(number=len(self.steps) + 1, **values))


def _t(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def _text(value: Any) -> str:
    return str(getattr(value, "value", value))


def _work_item(home: Any, work_id: str | None) -> dict[str, Any]:
    for item in home.work_items():
        if item.get("work_id") == work_id or item.get("id") == work_id:
            return dict(item)
    items = home.work_items(status="open")
    return dict(items[-1]) if items else {}


def run(scenario: str = "regular", *, resolve: bool = False, kit: Kit | None = None) -> Trace:
    """Run one scenario and return its trace."""
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}; choose one of {', '.join(SCENARIOS)}")
    kit = kit or load()
    # The modules are importable once the kit is loaded.
    from eoh import scenario as eoh_model
    from eoh.model import Channel, Facts, OrderLine, Principal, QuoteEdition, Receipt, Role
    from eoh.quotes import QuoteBook
    from eoh.service import Directory, HomeConfig, OrderHome
    from handoff_home import HandoffHome, journey

    trace = Trace(scenario, kit)

    # Quote and order in M03 Every Order Has a Home.
    book = QuoteBook([QuoteEdition(QUOTE[0], QUOTE[1], ORG, "accepted", date(2027, 3, 31))])
    reason = book.check(QUOTE[0], QUOTE[1], ORG, date(2027, 1, 12))
    trace.add(
        stage="Quote",
        module="M03",
        event=f"Customer cites quote {QUOTE[0]}, edition {QUOTE[1]}",
        status="binds" if reason is None else reason,
        evidence="the accepted edition, valid until 2027-03-31",
    )
    orders = OrderHome(
        HomeConfig(
            approved_locations=frozenset({"NLRTM", "USHOU"}),
            place_names={"NLRTM": "Rotterdam", "USHOU": "Houston"},
        ),
        Directory(
            principals={
                "RHEIN-SHIP": Principal(
                    "RHEIN-SHIP", ORG, frozenset({Role.SHIPPING}), eoh_model.OPERATIONAL
                )
            },
            edi_partners={ORG: ORG},
            email_senders={},
        ),
        book,
        eoh_model.routing(),
    )
    line = OrderLine(1, 1, "40HC", date(2027, 1, 13), "KAISERAUGST-YARD")
    facts = Facts(QUOTE[0], QUOTE[1], "NLRTM", "USHOU", "HOUSTON-CONSIGNEE", (line,))
    receipt = Receipt(Channel.EDI, "EDI-MODEL-1001", _t("2027-01-12T07:15:00Z"), ORG, PO, facts)
    intake = orders.receive(receipt)
    order = orders.store.get(intake.order_ref)
    trace.m03_order_ref = intake.order_ref or ""
    trace.m03_key = (order.key.org_id, order.key.namespace, order.key.customer_order_id)
    trace.add(
        stage="Order",
        module="M03",
        event=f"EDI order {PO} received",
        status=intake.disposition.replace("_", " "),
        evidence=f"{intake.order_ref}, citing quote {QUOTE[0]}/{QUOTE[1]}",
    )
    orders.confirm_readback(intake.order_ref, _t("2027-01-12T07:15:04Z"))
    orders.accept(intake.order_ref, _t("2027-01-12T11:40:00Z"), "basel_export_desk", OWNER, DEPUTY)
    order = orders.store.get(intake.order_ref)
    trace.m03_quote = (order.quote[0], order.quote[1]) if order.quote else None
    bound = f"{order.quote[0]}/{order.quote[1]}" if order.quote else "no quote"
    trace.add(
        stage="Order",
        module="M03",
        event="Export desk accepts the order",
        status=_text(order.status),
        evidence=f"bound to quote {bound}; owner {order.owner}, deputy {order.deputy}",
    )

    # The same order in M04 Every Handoff Has a Home.
    home = HandoffHome()
    try:
        canon = home.canon
        journey.submit(home, journey.ORDER_FIXTURE)
        readback = home.record_readback(journey.readback_record(home))
        trace.add(
            stage="Handoff",
            module="M04",
            event="Customer sees the saved order before any booking",
            status="saved" if readback.authorized else f"refused: {readback.reason}",
            evidence=f"receipt {readback.receipt_id}",
        )
        accepted = canon.timeline_event("T04")
        home.accept_order(
            journey.ORDER,
            by_role=accepted["by_role"],
            quote_id=accepted["quote_id"],
            quote_edition=accepted["quote_edition"],
            at=accepted["at"],
        )
        trace.m04_key = tuple(journey.ORDER.parts())  # type: ignore[assignment]
        trace.m04_quote = (accepted["quote_id"], accepted["quote_edition"])
        trace.add(
            stage="Handoff",
            module="M04",
            event="Same order accepted in the handoff module",
            status="accepted",
            evidence=(
                f"quote {accepted['quote_id']}/{accepted['quote_edition']}, the edition M03 bound"
            ),
        )
        legs = []
        for event_id in ("T05", "T06", "T07", "T08"):
            journey.confirm_booking(home, event_id)
            event = canon.timeline_event(event_id)
            legs.append(f"{event['leg_id']}: {event['partner_id']}")
        trace.add(
            stage="Handoff",
            module="M04",
            event="Four legs booked, each with one partner",
            status="booked",
            evidence="; ".join(legs),
        )
        pickup = journey.ingest(home, journey.PICKUP_FIXTURES["api_edi"])
        trace.add(
            stage="Handoff",
            module="M04",
            event="Truck picks up the container at the Kaiseraugst yard",
            status=pickup.disposition,
            evidence=f"evidence {pickup.evidence_id}",
        )
        transport = [journey.ingest_event(home, e, "api_edi") for e in ("T10", "T11", "T12", "T13")]
        transport += [journey.ingest_event(home, e, "native") for e in ("T14", "T15", "T16", "T17")]
        statuses = {result.disposition for result in transport}
        trace.add(
            stage="Handoff",
            module="M04",
            event="Barge Duisburg to Rotterdam, ocean Rotterdam to Houston",
            status="verified" if statuses == {"verified"} else ", ".join(sorted(statuses)),
            evidence=f"{len(transport)} carrier events, ending with discharge at Houston",
        )
        filed = []
        for event_id in ("T18", "T19", "T20"):
            event = canon.timeline_event(event_id)
            if scenario == "missing-customs-release" and event["kind"] == "customs":
                continue
            home.record_release(
                journey.ORDER,
                kind=event["kind"],
                at=event["at"],
                reference=event["reference"],
                source=event["source"],
            )
            filed.append(event["kind"])
        missing = [kind for kind in RELEASES if kind not in filed]
        trace.add(
            stage="Handoff",
            module="M04",
            event="Release documents for the container at Houston",
            status="complete" if not missing else "incomplete",
            evidence=", ".join(f"{kind} release on file" for kind in filed)
            + ("" if not missing else "; missing: " + ", ".join(f"{k} release" for k in missing)),
        )
        gate = journey.ingest_event(home, "T21", "native")
        trace.add(
            stage="Handoff",
            module="M04",
            event="Ocean carrier gates the container out at Houston",
            status=gate.disposition,
            evidence=f"evidence {gate.evidence_id}",
        )
        collect = journey.ingest_event(home, "T22", "portal", leg="Drayage")
        handoff = "Dray trucker collects the container: the handoff"
        if collect.disposition == "verified":
            trace.add(
                stage="Handoff",
                module="M04",
                event=handoff,
                status="verified",
                evidence=f"evidence {collect.evidence_id}",
            )
            delivery = journey.ingest_event(home, "T23", "portal")
            trace.add(
                stage="Handoff",
                module="M04",
                event="Container delivered to the consignee in Houston",
                status=delivery.disposition,
                evidence=f"evidence {delivery.evidence_id}",
            )
            trace.handed_over = True
        else:
            item = _work_item(home, collect.work_id)
            detail = str(item.get("detail") or item.get("reason") or collect.reason or "")
            owner = (
                str(item.get("owner") or item.get("owner_role") or item.get("assignee") or "")
                or "Houston import desk (work item " + str(collect.work_id) + ")"
            )
            trace.blocked_by = str(collect.reason or "")
            trace.add(
                stage="Handoff",
                module="M04",
                event=handoff,
                status="HELD",
                evidence=f"{collect.reason}: {detail}",
                owner=owner,
                next_step="file the customs release; the held collection is then verified by rule",
            )
            if resolve:
                event = canon.timeline_event("T18")
                promoted = home.record_release(
                    journey.ORDER,
                    kind=event["kind"],
                    at=event["at"],
                    reference=event["reference"],
                    source=event["source"],
                )
                done = collect.evidence_id in promoted
                trace.add(
                    stage="Handoff",
                    module="M04",
                    event=f"Customs release {event['reference']} is filed",
                    status="handoff resumes" if done else "still held",
                    evidence=f"held collection {collect.evidence_id} verified by rule",
                )
                trace.handed_over = done
    finally:
        home.close()
    return trace
