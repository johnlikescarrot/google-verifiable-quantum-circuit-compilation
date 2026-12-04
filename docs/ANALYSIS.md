# Analysis status and evidence

The requested ten-source analysis is **not complete**. The initial Actions run [47364804539](https://github.com/johnlikescarrot/google-verifiable-quantum-circuit-compilation/actions/runs/47364804539) failed at the Kaggle secrets check, before downloading the code, data or logs. The public webpage was inspected during preliminary research, but that does not substitute for obtaining and examining every file. The Kaggle code-list API does not expose the webpage's `excludeNonAccessedDatasources` filter, so the API order must be compared against the requested webpage before claiming an exact top ten.

Preliminary notebook descriptions suggested that several public notebooks reproduce a portfolio reported around 33.62344. This is an unverified lead, not a claim that all ten downloaded entries are identical or that a selected archive will achieve this score. The leading score specified in the request is 35.26648. Beating it from 33.62344 would require improving the product of the three cost ratios by approximately `(35.26648 / 33.62344)^3 - 1`, or 15.4%, assuming the same scoring conditions.

A local test of the competition sample's chemistry verifier returned `PASS`, with score/cost 3355599588.3155375, lambda_eff 49.30136925057439, 93,237 Toffolis and 730 qubits. This is not verification of any top-ten or optimized submission; the other two verifiers were not completed locally. The verifier's returned chemistry cost is not the overall leaderboard score.

## Remaining analysis

- Capture the actual ordered list, notebook versions, access restrictions and timestamps; compare with the exact filtered webpage.
- Inspect every accessible notebook, run log, output file and referenced data; record sources and licenses. Dataset and dependency versions can differ from those originally used; the collector needs independent version checks.
- Compare component hashes, verify candidate compatibility and measure official costs under controlled salts. Identify where source material is missing or cannot be accessed.
- Implement and validate any genuine circuit improvements, then calculate and evaluate a full submission. There is currently no evidence of a >35.26648 candidate.
