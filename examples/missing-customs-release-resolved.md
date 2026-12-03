# Freight Order Demo

- Freight Order Demo · scenario: missing-customs-release
- Control Before Scale Edition 1.0, commit 90883d4: 157 module files verified against SHA256SUMS.txt
- Order: ORG-MODEL-RHEIN / PO-MODEL-8801 · quote Q-MODEL-2207, edition 1 · M03 order EO-MODEL-0241

| # | Stage | Module | Event | Status | Evidence, owner and next step |
|---:|---|---|---|---|---|
| 1 | Quote | M03 | Customer cites quote Q-MODEL-2207, edition 1 | binds | the accepted edition, valid until 2027-03-31 |
| 2 | Order | M03 | EDI order PO-MODEL-8801 received | new order | EO-MODEL-0241, citing quote Q-MODEL-2207/1 |
| 3 | Order | M03 | Export desk accepts the order | accepted | bound to quote Q-MODEL-2207/1; owner BSL-EXP-01 (MODEL), deputy BSL-EXP-02 (MODEL) |
| 4 | Handoff | M04 | Customer sees the saved order before any booking | saved | receipt CR-E62C36A38DE6 |
| 5 | Handoff | M04 | Same order accepted in the handoff module | accepted | quote Q-MODEL-2207/1, the edition M03 bound |
| 6 | Handoff | M04 | Four legs booked, each with one partner | booked | truck: TRK-MODEL-ALB; barge: BRG-MODEL-RHEIN; ocean: OCN-MODEL-GULF; dray: DRY-MODEL-GULF |
| 7 | Handoff | M04 | Truck picks up the container at the Kaiseraugst yard | verified | evidence EV-32993425AB28 |
| 8 | Handoff | M04 | Barge Duisburg to Rotterdam, ocean Rotterdam to Houston | verified | 8 carrier events, ending with discharge at Houston |
| 9 | Handoff | M04 | Release documents for the container at Houston | incomplete | line release on file, terminal release on file; missing: customs release |
| 10 | Handoff | M04 | Ocean carrier gates the container out at Houston | verified | evidence EV-E68C2A6EE138 |
| 11 | Handoff | M04 | Dray trucker collects the container: the handoff | HELD | RELEASE_MISSING: missing releases: customs<br>owner: houston_import_desk<br>next: file the customs release; the held collection is then verified by rule |
| 12 | Handoff | M04 | Customs release CUS-MODEL-1 is filed | handoff resumes | held collection EV-0829727BF4A4 verified by rule |

Same order and quote in both modules: yes
Result: HANDED OVER. Every status change has its evidence on file.
