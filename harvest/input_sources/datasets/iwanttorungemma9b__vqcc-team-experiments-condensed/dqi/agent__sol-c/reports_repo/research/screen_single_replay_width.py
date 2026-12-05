"""Screen the lead's 19:20 saved-ratio proposal against authenticated cd71.

This is a native-schedule inventory, not a lower bound on a redesigned circuit.
The lifetime producer is intentionally recorded as syntactic: it does not prove
that a live value is independent or that a clean value can be borrowed longer.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

W = Path('out/work/reverse_arch')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 << 20), b''):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--source', default='/tmp/solc_fused_v2_build/base.kmx')
    args = parser.parse_args()
    auth = json.loads((W / 'current_groups/full_source_authentication.json').read_text())
    source_hash = sha(args.source)
    assert source_hash == auth['source_sha256']
    life_path = W / 'cd71_full_liveness.json'
    life = json.loads(life_path.read_text())
    assert life['lines'] == 60858577 and life['max'] == 892
    interfaces_path = W / 'current_groups/interfaces.json'
    interfaces = json.loads(interfaces_path.read_text())['groups']
    rows = []
    for interface in interfaces:
        start, end = interface['core_start'], interface['core_end']
        live = {q for q, a, z in life['lifetimes'] if a <= start < z}
        entry_free = sorted(set(range(840, 892)) - live)
        events = {}
        for q, a, z in life['lifetimes']:
            if start < a < end:
                events.setdefault(a, []).append((q, True))
            if start < z < end:
                events.setdefault(z, []).append((q, False))
        peak, minimum, first_peak = len(live), len(live), start
        for line, changes in sorted(events.items()):
            for q, entering in sorted(changes, key=lambda item: item[1]):
                if entering:
                    live.add(q)
                else:
                    live.discard(q)
            if len(live) > peak:
                peak, first_peak = len(live), line
            minimum = min(minimum, len(live))
        assert peak == 892
        # The generic exact core has two distinct arbitrary 24-bit work inputs.
        r = interface['input_R']['q']
        u = interface['input_U']['q']
        clean = interface['input_clean']
        assert len(set(r + u)) == 48
        assert not set(clean) & set(r + u)
        rows.append(dict(node=interface['node'], group_id=interface['group_id'],
                         core_start=start, core_end=end,
                         syntactic_entry_free=entry_free,
                         syntactic_core_peak=peak, first_peak=first_peak,
                         syntactic_core_minimum=minimum,
                         proved_entry_clean=clean,
                         arbitrary_work_input_R=r, arbitrary_work_input_U=u,
                         independent_interface_scope='generic local core, not a reachability bound'))
    old_q, old_t = 892, 394698
    gross_saving = 23562 / 2
    extra = 24
    new_q = old_q + extra
    cost_ratio = new_q**2 * (old_t - gross_saving) / (old_q**2 * old_t)
    report = dict(
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        status='NO_24_WIRE_SLACK_IN_UNCHANGED_NATIVE_NORMALIZERS',
        candidate_sha256=auth['candidate_sha256'], source_sha256=source_hash,
        source_bytes=Path(args.source).stat().st_size,
        artifacts={str(p): sha(p) for p in [life_path, interfaces_path,
                   Path('out/research/all_liveness.cpp'), Path(__file__)]},
        methods=['fresh full-source syntactic lifetime scan',
                 'existing full-prefix constant proofs and exact generic core interfaces'],
        limitations=['syntactic occupancy is not an algebraic width lower bound',
                     'the all-input local interface over-approximates reachable decoder states',
                     'a redesigned normalizer or different storage scheme remains possible',
                     'no one-traversal circuit, phase proof, or exact T-saving ledger exists yet'],
        nodes=rows,
        optimistic_fixed_R_static_cost_screen=dict(
            base_Q=old_q, base_static_T=old_t,
            assumed_T_saved=gross_saving, added_wires=extra, resulting_Q=new_q,
            cost_ratio=cost_ratio, cost_increase_percent=100 * (cost_ratio - 1),
            T_needed_to_break_even=old_t * (1 - old_q**2 / new_q**2),
            maximum_extra_wires_at_this_saving=old_q * ((old_t / (old_t-gross_saving))**0.5 - 1),
            scope='estimate only: half the cited 23562 excess, no additional work charged'))
    output = W / 'single_replay_width_screen.json'
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], nodes=len(rows),
                          cost_screen=report['optimistic_fixed_R_static_cost_screen']), indent=2))


if __name__ == '__main__':
    main()
