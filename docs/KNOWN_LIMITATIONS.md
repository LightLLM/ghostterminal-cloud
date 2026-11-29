# Known Limitations

## Technical

1. **M004 potentially equivalent in current model.** The PHANTOM-9000 uses a single-location-per-item model, so internal transfers conserve quantity by construction. M004's defect (destination credited without source debit) manifests as location-tracking divergence, which the quantity-based comparison does not observe. A multi-location inventory model would make M004 fully detectable.

2. **M006 undetected by the scenario suite.** Consecutive duplicate operations produce identical final state; only the transaction log length differs. The unit test `test_r006_duplicate_transactions` detects it; extending the differential comparison to transaction counts would close this gap.

3. **Interactive session state is a singleton.** The demo legacy and modern engines are process-global. Concurrent visitors share interactive state. Verification scenarios are properly isolated (fresh engines per scenario).

4. **Fingerprints are not equivalence proofs.** Matching SHA-256 fingerprints demonstrate matching serialized results for the executed scenario suite only. They are not formal verification, certification, or a digital signature.

5. **Property-based tests are bounded.** Hypothesis runs 100 examples per property (50 for replay). This is not exhaustive testing.

6. **Error classification relies on message content.** The error category classifier matches keywords in rejection messages. A modernization that changes wording could be misclassified as an unknown-category divergence. The categories themselves (insufficient_stock, etc.) are stable.

## Product

7. **Simulated legacy system.** The PHANTOM-9000 is fictional. No real industrial equipment or customer data is involved.

8. **No real legacy adapters.** Real modernization would require adapters for actual legacy systems (mainframe emulators, flat-file readers, database bridges).

9. **Single dataset.** One 15-item fixture. Real verification would version and test multiple datasets.

## Competition

10. **Deployment not yet live.** Public deployment requires user authorization and a hosting target.
