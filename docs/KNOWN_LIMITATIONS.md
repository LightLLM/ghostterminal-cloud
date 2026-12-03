# Known Limitations

## Technical

1. ~~M004 potentially equivalent in current model~~ **CLOSED (2026-12-03).** M004 now genuinely breaks location tracking, and the differential engine compares the affected item's location. Detected by S014.

2. ~~M006 undetected by the scenario suite~~ **CLOSED (2026-12-03).** The differential engine now compares transaction record counts; scenario S026 executes consecutive identical receives. Detected (legacy records 2, modern records 1).

3. ~~Interactive session state is a singleton~~ **CLOSED (2026-12-03).** Each browser tab sends an `X-Session-Id`; the API keeps separate engines and a separate active-mutation set per session. **Remaining:** sessions live in memory, so they reset when the server restarts, and at most 500 are kept (least-recently-used evicted). Requests without a session id share one default session.

4. **Fingerprints are not equivalence proofs.** Matching SHA-256 fingerprints demonstrate matching serialized results for the executed scenario suite only. They are not formal verification or certification.

5. **Property-based tests are bounded.** Hypothesis runs 100 examples per property (50 for replay). This is not exhaustive testing.

6. **Error classification relies on message content.** The error category classifier matches keywords in rejection messages. A modernization that changed wording without changing semantics could be misclassified as unknown-category divergence. The categories themselves (insufficient_stock, invalid_item, invalid_location, invalid_quantity) are stable.

7. **Reconciliation comparison is count-based.** The differential engine compares accepted-transaction counts. A mutation that altered reconciliation *content* without changing counts would not be detected by this check.

## Product

8. **Simulated legacy system.** The PHANTOM-9000 is fictional. No real industrial equipment or customer data is involved.

9. **No real legacy adapters.** Real modernization would require adapters for actual legacy systems (mainframe emulators, flat-file readers, database bridges).

10. **Single dataset.** One 15-item fixture. Real verification would version and test multiple datasets.

