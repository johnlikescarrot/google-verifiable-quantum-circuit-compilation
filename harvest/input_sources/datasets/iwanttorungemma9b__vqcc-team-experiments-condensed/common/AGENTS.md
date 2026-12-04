# Google Quantum AI — Circuit Compilation

## Objective
Maximize the official Kaggle score while satisfying
all verification requirements.

## Research methodology
- Treat this as open-ended algorithmic research.
- Explore mathematical transformations, alternative
  circuit architectures, and approximation methods.
- Prefer measured improvements over speculation.
- Optimize the actual task-specific cost functions.
- Prioritize experiments by expected score gain,
  verification cost, and likelihood of success.

## Experimental workflow
- Never overwrite the best verified candidate.
- Use quick preliminary checks, then the official
  verifier before declaring success.
- Log hypotheses, resource metrics, failures,
  execution times, and measured scores.
- Distinguish local results from Kaggle scores.
- Test robustness; never exploit verifier weaknesses.
- Preserve reproducible experiments.

## Autonomy
- Explore promising hypotheses independently.
- Investigate failures and reuse useful insights.
- Avoid repeating unsuccessful experiments.
- Preserve the strongest verified solutions.

## Constraints
- Do not modify official verifiers or reference data.
- Respect competition rules.
- Never claim gains without verification evidence.

## Remote Host Device & GPU Access
You have direct SSH execution access to the host PC (`WS`, equipped with NVIDIA RTX 3070):
- Execute commands on the host: `ssh ws-pc "<command>"`
- Execute commands as root: `ssh ws-pc-root "<command>"`
- Example: `ssh ws-pc "nvidia-smi"`
You can run any compute jobs, scripts, or controls on this device remotely.
