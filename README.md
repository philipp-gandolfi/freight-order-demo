# Freight Order Demo

[![tests](https://github.com/philipp-gandolfi/freight-order-demo/actions/workflows/tests.yml/badge.svg)](https://github.com/philipp-gandolfi/freight-order-demo/actions/workflows/tests.yml)

**Shows how one order reference carries from quote to order to handoff, and how a missing customs release stops the handoff before the container leaves the terminal.**

Status: `alpha` · Python 3.13 · Runs two modules of [Control Before Scale](https://github.com/philipp-gandolfi/control-before-scale) on model data

## Try it in five minutes

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/philipp-gandolfi/freight-order-demo?quickstart=1)

**No install:** open a codespace, wait until the terminal is ready (about two minutes), then run `freight-order-demo --scenario missing-customs-release`. A codespace runs on the free monthly hours of your own GitHub account.

With [uv](https://docs.astral.sh/uv/), which also fetches Python 3.13 if you do not have it:

```sh
git clone https://github.com/philipp-gandolfi/freight-order-demo
cd freight-order-demo
uv run freight-order-demo                                              # the regular flow
uv run freight-order-demo --scenario missing-customs-release           # the blocked handoff
uv run freight-order-demo --scenario missing-customs-release --resolve # the document arrives
```

With pip and Python 3.13:

```sh
git clone https://github.com/philipp-gandolfi/freight-order-demo
cd freight-order-demo
python3.13 -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
freight-order-demo --scenario missing-customs-release
```

The first run downloads Control Before Scale at one pinned commit and checks every file of the two modules against the kit's published `SHA256SUMS.txt`. No account, no API key, no other package. If you only want to look, the three runs are in [`examples/`](examples/).

## What you will see

The blocked run, shortened:

```
 #  Stage   Module Status           Event
 1  Quote   M03    binds            Customer cites quote Q-MODEL-2207, edition 1
 2  Order   M03    new order        EDI order PO-MODEL-8801 received
 3  Order   M03    accepted         Export desk accepts the order
 4  Handoff M04    saved            Customer sees the saved order before any booking
 ...
 9  Handoff M04    incomplete       Release documents for the container at Houston
                                    line release on file, terminal release on file; missing: customs release
10  Handoff M04    verified         Ocean carrier gates the container out at Houston
11  Handoff M04    HELD             Dray trucker collects the container: the handoff
                                    RELEASE_MISSING: missing releases: customs
                                    owner: houston_import_desk
                                    next: file the customs release; the held collection is then verified by rule

Same order and quote in both modules: yes
Result: BLOCKED. The container stays at the terminal until the missing document is on file.
```

Full runs: [regular](examples/regular.md) · [blocked](examples/missing-customs-release.md) · [blocked, then resolved](examples/missing-customs-release-resolved.md)

## The problem

One ocean shipment passes through many hands. Sales quotes it, an export desk accepts it, and a trucker, a barge operator, an ocean carrier and a dray company each move it for a while. Every handoff is a place where the reference gets lost, or where a status moves on without the document that should allow it. In practice someone finds out at the terminal gate.

Control Before Scale answers with one rule: every business object gets a home, and a status changes only when its evidence is on file. This demo shows that rule across two modules on one model order.

## What the demo does

1. **Quote (M03).** The customer's order cites quote Q-MODEL-2207, edition 1. M03 checks that this is the edition the customer accepted and that it is still valid.
2. **Order (M03).** M03 receives the EDI order PO-MODEL-8801 for the fictional customer ORG-MODEL-RHEIN, gives it the internal reference EO-MODEL-0241 and binds it to the quote when the export desk accepts it, with an owner and a deputy.
3. **Handoff (M04).** M04 takes the same order key: the customer sees the saved order before any booking, the order is accepted with the same quote edition, four legs are booked with one partner each, and every carrier event must come from the booked partner on the booked leg.
4. **The handoff at Houston.** The dray company may collect the container only when the customs, line and terminal releases are on file. Without the customs release, the collection is held, a work item goes to the Houston import desk, and nothing moves on. Once the release is filed, the held collection is verified by rule.
5. **The check.** At the end the demo compares the order key and the quote edition that M03 and M04 hold. They must be identical.

## Run the tests

```sh
uv run python -m unittest -v
```

Seven integration tests: the regular flow keeps one reference from quote to handoff and ends with the delivery; a missing customs release blocks the handoff with one held step, its owner and its next step; the handoff resumes once the release is filed; and the kit check refuses a changed module file. GitHub Actions runs the tests and both scenarios on every push.

## Status: alpha

The demo is tested end to end on model data, and the two modules it runs come with 348 (M03) and 113 (M04) tests of their own in Control Before Scale. Limits:

- It connects M03 and M04 through the shared order key and quote edition. The data contract that Control Before Scale proposes to connect all modules is not built, and the quote module M02 is not part of this demo yet.
- M03 and M04 were written around two different model orders. The demo feeds M04's model order to M03, so both modules work on the same facts.
- In M04, events after the pickup stay internal evidence; the pilot publishes only "saved" and "picked up" to the customer.
- Nothing here has run in a live company environment.

## How this was built

Philipp Gandolfi set the flow, the handoff rule and the acceptance tests from more than ten years in international freight forwarding: one reference from quote to delivery, an owner for every open point, and no status without its document. AI coding assistants implemented Control Before Scale; this demo was implemented with Claude and accepted against its seven tests. The demo runs the published modules unchanged and verifies them before every run.

## License

You may run this demo locally to evaluate it: section 9 of the Gandolfi Insight company license, see [LICENSE.txt](LICENSE.txt) and [NOTICE.txt](NOTICE.txt). Any other use requires a written agreement with Gandolfi Insight.

## Fictional case

Kinward Freight and every organization, person, reference, container and time in the data are fictional and marked MODEL. Kaiseraugst, Duisburg, Rotterdam and Houston are real places used for a fictional route.

## Contact

Philipp Gandolfi · [philipp.gandolfi@gmail.com](mailto:philipp.gandolfi@gmail.com) · [LinkedIn](https://www.linkedin.com/in/grinderxxi)
