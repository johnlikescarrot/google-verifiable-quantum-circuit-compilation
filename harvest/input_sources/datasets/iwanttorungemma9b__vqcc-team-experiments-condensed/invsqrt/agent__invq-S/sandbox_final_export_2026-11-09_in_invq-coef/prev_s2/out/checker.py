"""Checker for invq-S span contract.

Uses the lead-supplied exact all-input/all-outcome liveness for inv_best
(bundle/relay_1810/invq_I_analysis/integrator_liveness_full.json).
"""
import json
from pathlib import Path

W=Path("/home/user/work")
contract=json.load(open(W/"out/contract.json"))
live=json.load(open(W/"bundle/relay_1810/invq_I_analysis/integrator_liveness_full.json"))
b=live["boundaries"]

def same(a,bq):
    return sorted(a)==sorted(bq)

entry_ok = same(contract["entry"]["live_qubits"], b["23666"]["live"])
exit_ok = same(contract["exit"]["live_qubits"], b["47928"]["live"])
span_peaks = [iv for iv in live["peak_intervals"] if iv[0] >= contract["span"]["start_line"]]
peak_ok = len(span_peaks) == contract["span"]["q62_peak_interval_count"]

result={
 "entry_contract_match": entry_ok,
 "exit_contract_match": exit_ok,
 "span_q62_interval_count_match": peak_ok,
 "span_q62_interval_count": len(span_peaks),
 "verdict": "PASS" if (entry_ok and exit_ok and peak_ok) else "FAIL",
}
print(json.dumps(result,indent=2))
raise SystemExit(0 if result["verdict"]=="PASS" else 1)
