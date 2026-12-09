# Study Summary: Kaggle Verifiable Quantum Circuit Compilation

**Date:** 2026-12-09  
**Branch:** arena/a045f048-google-verifiable-quantum-circ  
**Objective:** Achieve submission score > 35.60678

## Workflows Executed

### 1. Download and Analyze Top 10 Kaggle Entries (Run 48321921181)
- **Status:** FAILED (8m14s)
- **Reason:** KAGGLE_API_TOKEN secret not configured
- **Error:** "Kaggle download failed after 3 attempts" - authentication errors

### 2. Build and Optimize Submission (Run 48321952081)
- **Status:** FAILED (3h46m28s)
- **Reason:** Archive rejected by monotonic gate
- **Detail:** Built submission did not beat incumbent score of 33.625

## Analysis Findings

### Current State (from repository analysis)
- **Best verified score:** 33.6252 (Kaggle-confirmed, submission 59526548)
- **Target:** 35.60678 (already achieved by "Entangled Team" on leaderboard)
- **Gap:** 18.75% cost product reduction required

### Top 10 Public Code Entries
The top 10 Kaggle CODE entries all deduplicate to ONE portfolio:
- 1 unique invsqrt (SHA: 19ac00a3...)
- 1 unique dqi (SHA: 0af13d33...)  
- 3 dfthcsos families, only 1 on the 33.62 frontier

**Conclusion:** The public corpus is a hard ceiling at ~33.625. Recombination cannot help.

### Leaderboard vs Public Corpus
The leaderboard shows scores much higher than the top 10 code entries:
- #1: Entangled Team at 35.60678
- #2: Z³C¹oherence at 35.51231
- #3: Cat with 2 Qubits at 35.03188

These high scores exist but are NOT in the top 10 public notebooks, indicating they come from private notebooks or different circuit configurations.

### Why 35.60678 is Not Achievable with Current Corpus

From `analysis/FULL_STUDY_2026-12-08.md`:

> "Closing the remaining 18.7% cost product requires a **new circuit family** for at least two benchmarks. That is a research result that needs the kickmix ABI, the verifier sources, the FeMoCo76o113e integral file and hours of multi-salt simulation per candidate."

| Task | Current | Required for 35.60678 | Feasible? |
|------|---------|----------------------|-----------|
| invsqrt Q | 36 | 30.32 | NO - needs ≤8 scratch qubits |
| dqi Q | 900 | 825.92 | NO - below 840 syndrome qubits |
| dfthcsos T×Q | 5,212,350 | 4,389,583 | needs new loader/factorization |

### Lambda Lever (Explored and Falsified)
The Lambda reduction approach was explored in `analysis/LAMBDA_FRONTIER_2026-12-08.md` and found to be a dead end:
- Lambda 282.42 → 144.42 (achievable by H2_I collapse)
- But E_gap rises in lockstep, making lambda_eff WORSE
- Score: 33.618 → 32.905 (worse, not better)

## Requirements for Future Success

1. **KAGGLE_API_TOKEN** must be configured as a GitHub Secret
2. **New circuit families** needed for at least 2 benchmarks
3. **Access to private notebooks** or alternative circuit configurations
4. **Research-level work** requiring kickmix ABI, verifier sources, FeMoCo integral file

## Files Generated
- analysis/STUDY_SUMMARY_2026-12-09.md (this file)
- Verification summary artifact from build workflow (available in GitHub Actions)

## Conclusion

Achieving >35.60678 with the current public corpus is **not possible**. The repository's analysis correctly identifies that this requires structural circuit changes beyond what's available in the top 10 public notebooks. The leaderboard shows 35.60678 is achievable by other teams, but their approaches are not publicly available.
