# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0
# Credits: Opus and Astra.
"""Agent loader2 (tail_resynth_d = tail_resynth_c + emission retry): re-synthesize the TAIL (outputs K..14) of a finished v13 loader certificate, any mode
(second_framed or first_raw) and any work cap, keeping every step of outputs 0..K-1 byte-identical.

Why (measured on the cap-19 second loader 75s and the cap-20 first loader 60s): v13b only offers the in-place FULL
book plans of <= inplace_max products; when the full book fails it falls back to the standard book (cap-1 work
functions, fresh product target) with low = inplace_max + 1, so at narrow caps the tail steps never search the
cheaper count on the standard book (whose plans are always emittable). Here each tail step searches the target count
(--products) on the standard book and on the full book (alternating slices) for --step-seconds, then falls back to
target+1, target+2 ... with --fallback-seconds each. Emission, frames, A12 finish and the JSON schema are exactly the
constructor's (same RetiringChart, same v13 emit functions), so replay_loader_v2.py checks the result.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import sys
import time
from pathlib import Path

LS = Path('/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/loader/ls')
sys.path.insert(0, str(LS))
from bank_frontier import checked_model, raw_functions, serialize, cb, MODEL_SHA  # noqa: E402
from adaptive_product_bank import FULL  # noqa: E402
from input_retiring_loader import RetiringChart  # noqa: E402

spec = importlib.util.spec_from_file_location('v13_for_tail_c', LS / 'loader_v13b.py')
v13 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v13)


def parity(mask, funcs):
    return cb.parity_function(mask, funcs)


HERE2 = Path(__file__).resolve().parent


BINARY = ['ps2m.bin']


def product_search(book, targets, *, products, seconds, seed, inner=64, leftmask=0):
    """v13.product_subspace2 with the loader2 binary ps2m.bin (optional left-factor mask; 0 = whole book)."""
    import subprocess
    text = f'{book.width} {len(targets)} {products} {10**15} {seed} {seconds}\n'
    text += '\n'.join(hex(v) for v in book.functions) + '\n'
    text += '\n'.join(hex(v) for v in targets) + '\n' + f'{inner}\n{leftmask}\n'
    binary = BINARY[0]
    n = book.width
    prefix_dim = 1 + n + (products - 1) * n - (products - 1) - (products - 1) * (products - 2) // 2
    if binary == 'ps4g.bin' and 128 - prefix_dim > 60:
        binary = 'ps4g128.bin'   # ps4g keeps the quotient in 64 bits: small books / few products use the 128-bit copy
    answer = subprocess.run([str(HERE2 / binary)], input=text, text=True, capture_output=True, check=True,
                            timeout=seconds + 10).stdout.split()
    if not answer or answer[0] != 'FOUND':
        return None, dict(status=answer[0] if answer else 'EMPTY', trials=int(answer[1]) if len(answer) > 1 else 0)
    targetmask = int(answer[2]); factors = list(map(int, answer[3:])); assert len(factors) == products
    columns = [book.full] + list(book.functions)
    columns += [cb.parity_function(left, book.functions) & right for left in factors for right in book.functions]
    target = cb.parity_function(targetmask, targets); solution = cb.BinarySpan(columns).solve(target)
    assert solution is not None
    constant = bool(solution & 1); linear = (solution >> 1) & ((1 << book.width) - 1); edges = set()
    for j, left in enumerate(factors):
        right = (solution >> (1 + book.width + j * book.width)) & ((1 << book.width) - 1)
        for a in cb.bits(left):
            for b in cb.bits(right):
                if a == b:
                    linear ^= 1 << a
                else:
                    edge = tuple(sorted((a, b)))
                    if edge in edges:
                        edges.remove(edge)
                    else:
                        edges.add(edge)
    plan = cb.factor_polynomial(book.width, constant, linear, edges)
    assert plan.and_count <= products and plan.evaluate_factored_functions(book.functions, book.full) == target
    return plan, dict(status='FOUND', trials=int(answer[1]), left_factors=factors, target_combination=targetmask,
                      leftmask=leftmask)


def unembed(mask):
    return (mask & ((1 << 12) - 1)) | ((mask >> 13) << 12)


def embed(mask):
    return (mask & ((1 << 12) - 1)) | ((mask >> 12) << 13)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('certificate')
    ap.add_argument('--out', required=True)
    ap.add_argument('--start', type=int, required=True, help='first output index (0..14) to re-synthesize')
    ap.add_argument('--products', type=int, required=True, help='target product count per tail step')
    ap.add_argument('--step-seconds', type=float, default=120)
    ap.add_argument('--fallback-seconds', type=float, default=40)
    ap.add_argument('--slice', type=float, default=10)
    ap.add_argument('--order', default='standard,full')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--inner', type=int, default=64)
    ap.add_argument('--write-if-at-most', type=int, default=999)
    ap.add_argument('--products-at', default='', help='per-output target overrides, e.g. 0:4,1:3')
    ap.add_argument('--seconds-at', default='', help='per-output step budget overrides, e.g. 0:300,14:200')
    ap.add_argument('--cap', type=int, default=0, help='continue at another work cap (prefix peak must fit)')
    ap.add_argument('--bank', default='', help='with --start 0: rebuild the helper bank from this bank JSON (v13b encoding)')
    ap.add_argument('--bank-size', type=int, default=99)
    ap.add_argument('--exact0', action='store_true', help='output 0: exact minimum plan by exhaustive enumeration (s0exact)')
    ap.add_argument('--plan-index', type=int, default=-1, help='with --exact0: which minimum plan (default random)')
    ap.add_argument('--abort-above', type=int, default=999, help='stop when the total plus target x remaining steps + 1 exceeds this')
    ap.add_argument('--binary', default='ps2m.bin', help='ps2m.bin (random last factor) or ps4g.bin (Gray-code last factor)')
    ap.add_argument('--restrict-left', default='full', help="books whose left factors stay in span(fixed, loaded): 'full', 'standard,full' or 'none'")
    args = ap.parse_args()
    BINARY[0] = args.binary
    data = json.loads(Path(args.certificate).read_text())
    assert data['status'] == 'COMPLETE_MATHEMATICAL_LOADER_NOT_NATIVE' and data['model_sha256'] == MODEL_SHA
    mode, cap = data['mode'], (args.cap or data['work_cap'])
    model = checked_model()
    original = raw_functions(False)
    physical = list(original)
    if mode == 'second_framed':
        physical[3] = original[3] ^ original[2] ^ (original[1] & (original[2] ^ original[5]))
        fixed, reusable, other = [3, 5, 6], [0, 1, 2, 4], 27
    else:
        assert mode == 'first_raw'
        fixed, reusable, other = list(range(7)), [], 26
    assert data['fixed_address_slots'] == fixed and data['reusable_input_slots'] == reusable
    raw = [physical[i] for i in fixed]
    alloutputs = cb.word_functions(model['A'], 13) + cb.word_functions(model['stored_slope'], 3)
    output_bits = list(range(12)) + [13, 14, 15]
    outputs = [alloutputs[i] for i in output_bits]
    summaries = data['output_summaries']
    synthesized = [s for s in summaries if s['output_index'] < 15]
    assert len(synthesized) == 15 and summaries[-1]['output_index'] == 15
    K = args.start
    assert 0 <= K <= 14
    products_at = {int(a): int(b) for a, b in (x.split(':') for x in args.products_at.split(',') if x)}
    seconds_at = {int(a): float(b) for a, b in (x.split(':') for x in args.seconds_at.split(',') if x)}
    loaded = [unembed(s['target_mask']) for s in synthesized[:K]]
    work = [physical[i] for i in reusable]
    frames, prefix, toffolis, peak, banks = 0, [], 0, len(work), 0
    for item in data['steps']:
        kind = item['kind']
        if K == 0 and kind != 'bank':
            break
        if kind in ('bank', 'CCX_new_coordinate'):
            work.append(int(item['truth'], 16)); toffolis += item['Toffolis']; banks += kind == 'bank'
        elif kind == 'Clifford_zero_dependent_coordinate':
            assert work[item['index']] == int(item['truth'], 16); work.pop(item['index'])
        elif kind == 'Clifford_frame_then_HMR':
            assert item['old_work'] == [hex(t) for t in work]
            work = [int(t, 16) for t in item['retained_truths']]
        elif kind == 'virtual_affine_product':
            pass
        elif kind == 'XOR_product_existing_coordinate':
            assert work[0] == int(item['old_truth'], 16)
            work[0] ^= int(item['product_truth'], 16); toffolis += item['Toffolis']
        else:
            raise AssertionError(('prefix ran past the synthesized outputs', kind))
        peak = max(peak, len(work))
        prefix.append(item)
        if kind == 'Clifford_frame_then_HMR' and item['label'] == 'retain_complete_output_and_useful_products':
            frames += 1
            if frames == K:
                break
    assert frames == K
    expected = banks + sum(s['actual_Toffolis'] for s in synthesized[:K])
    assert toffolis == expected, (toffolis, expected)
    bank_sha = None
    if args.bank:
        # exactly loader_v13b.py's bank emission, from a bank JSON
        from bank_frontier import make_bank, restore
        from adaptive_product_bank import affine_product
        assert K == 0
        bank_path = Path(args.bank)
        bank = json.loads(bank_path.read_text())
        bank['steps'] = bank['steps'][:args.bank_size]
        bank_sha = hashlib.sha256(bank_path.read_bytes()).hexdigest()
        helpers, original_steps = make_bank(physical, bank)
        functions, prefix, work = list(physical), [], [physical[i] for i in reusable]
        for record in original_steps:
            plan = restore(record['plan'])
            assert plan.and_count == 1
            left, right, _, _ = plan.products[0]
            left_truth = cb.parity_function(left, functions)
            right_truth = cb.parity_function(right, functions)
            affine = (FULL if plan.constant else 0) ^ cb.parity_function(plan.product_linear, functions)
            variables = raw + work
            actual = affine_product(variables, left_truth, right_truth)
            expression = cb.BinarySpan([FULL] + variables).solve(affine)
            assert expression is not None
            actual = cb.factor_polynomial(len(variables), actual.constant ^ bool(expression & 1),
                                          actual.linear ^ (expression >> 1), actual.edges)
            truth = actual.evaluate_factored_functions(variables, FULL)
            assert actual.and_count == 1 and truth == int(record['truth'], 16)
            prefix.append(dict(kind='bank', name=record['name'], truth=hex(truth), plan=serialize(actual), Toffolis=1))
            work.append(truth)
            functions.append(truth)
        assert helpers == work[len(reusable):]
        toffolis, peak = len(helpers), len(work)
    old_tail = sum(s['actual_Toffolis'] for s in synthesized[K:])
    assert peak <= cap, ('prefix peak above the requested cap', peak, cap)
    rng = random.Random(args.seed)
    chart = RetiringChart(raw, list(work), list(prefix), cap, rng)
    chart.ands, chart.peak = toffolis, peak
    outspan = cb.BinarySpan(outputs)
    new_summaries = [dict(s) for s in synthesized[:K]]
    began = time.monotonic()
    order = args.order.split(',')
    for index in range(K, 15):
        loaded_truths = [parity(m, outputs) for m in loaded]
        complement = v13.independent_complement(loaded, 15)
        targets = [parity(m, outputs) for m in complement]
        target = products_at.get(index, args.products)
        found, count, tries = None, target, []
        step_began = time.monotonic()
        if args.exact0 and index == 0:
            import s0exact
            pre0 = (list(chart.work), len(chart.steps))
            assert chart.frame(loaded_truths, cap - 1, label='v5_reserve_product_target')
            functions = raw + chart.work
            res = s0exact.exact_plans(functions, targets, keep=64, max_dim=31)
            assert res['status'] == 'EXACT', res.get('status')
            pick = args.plan_index % len(res['plans']) if args.plan_index >= 0 else rng.randrange(len(res['plans']))
            plan, cmask = res['plans'][pick]
            print(json.dumps(dict(exact0_plans=len(res['plans']), pick=pick, dim=res['dim'])), flush=True)
            found = (plan, functions, 'regular', dict(status='EXACT_S0', dim=res['dim'], hist=res['hist']), pre0)
            tries.append(dict(products=plan.and_count, book='exact0', width=len(functions), status='EXACT_MIN',
                              trials=2 ** res['dim'], shape='regular', leftmask=0))
        emit_failures = 0
        while True:
            while found is None:
                budget = seconds_at.get(index, args.step_seconds) if count == target else args.fallback_seconds
                t0 = time.monotonic()
                while found is None and time.monotonic() - t0 < budget:
                    for shape_try in (order if len(chart.work) >= cap else ['standard']):
                        remaining = budget - (time.monotonic() - t0)
                        if remaining <= 0.5:
                            break
                        saved = (list(chart.work), len(chart.steps))
                        limit = cap - 1 if shape_try == 'standard' else cap
                        label = 'v5_reserve_product_target' if shape_try == 'standard' else 'v12_full_book'
                        if not chart.frame(loaded_truths, limit, label=label):
                            chart.work = saved[0]; del chart.steps[saved[1]:]
                            continue
                        functions = raw + chart.work
                        book = cb.Codebook(functions, 128)
                        leftmask = 0
                        if (shape_try in args.restrict_left.split(',') and chart.work[:len(loaded)] == loaded_truths
                                and len(loaded) + 2 * count > cap - 1):
                            leftmask = (1 << (len(raw) + len(loaded))) - 1
                        plan, meta = product_search(book, targets, products=count,
                                                    seconds=min(args.slice, remaining),
                                                    seed=rng.randrange(1 << 30), inner=args.inner, leftmask=leftmask)
                        shape = None
                        if plan is not None:
                            shape = 'regular' if shape_try == 'standard' else v13.plan_shape(chart, plan, functions, loaded_truths)
                        tries.append(dict(products=count, book=shape_try, width=len(functions), status=meta['status'],
                                          trials=meta.get('trials'), shape=shape, leftmask=leftmask))
                        if plan is not None and shape is not None:
                            found = (plan, functions, shape, meta, saved)
                            break
                        chart.work = saved[0]; del chart.steps[saved[1]:]
                if found is None:
                    count += 1
            plan, functions, shape, meta, pre = found
            truth = plan.evaluate_factored_functions(functions, FULL)
            mask = outspan.solve(truth)
            assert mask is not None and cb.BinarySpan(loaded).solve(mask) is None
            ands_before, peak_before = chart.ands, chart.peak
            try:
                if shape == 'inplace':
                    charge = v13.emit_inplace(chart, plan, functions, loaded_truths, truth)
                else:
                    charge = chart.emit_plan(plan, functions, loaded_truths, truth)
                break
            except AssertionError as error:
                # a valid plan this chart cannot emit injectively within the cap: undo the frame + emission, search again
                chart.work, chart.ands, chart.peak = list(pre[0]), ands_before, peak_before
                del chart.steps[pre[1]:]
                emit_failures += 1
                tries.append(dict(products=plan.and_count, book='emit', status='EMIT_FAILED', error=str(error)[:160]))
                print(json.dumps(dict(output=index, emit_failed=emit_failures, error=str(error)[:120])), flush=True)
                if emit_failures > 30:
                    raise
                found = None
        loaded.append(mask)
        assert len(cb.BinarySpan(loaded).pivots) == len(loaded)
        new_summaries.append(dict(output_index=index, target_mask=embed(mask), planned_products=plan.and_count,
                                  actual_Toffolis=charge, plan=serialize(plan), inputs=[hex(v) for v in functions],
                                  search=dict(status='TAIL_RESYNTH_C', shape=shape, searches=tries),
                                  work_after=len(chart.work)))
        print(json.dumps(dict(output=index, charge=charge, shape=shape, total=chart.ands, work=len(chart.work),
                              step_seconds=round(time.monotonic() - step_began, 1),
                              seconds=round(time.monotonic() - began, 1))), flush=True)
        bound = chart.ands + sum(products_at.get(j, args.products) for j in range(index + 1, 15)) + 1
        if bound > args.abort_above:
            print(json.dumps(dict(status='ABORTED_BOUND', bound=bound, at_output=index)), flush=True)
            return
    truths = [parity(m, outputs) for m in loaded]
    assert chart.frame(truths, 15, label='v5_retain_complete_output_basis')
    assert chart.work == truths
    inverse, rows = cb.BinarySpan(loaded), []
    for bit in range(15):
        expression = inverse.solve(1 << bit)
        assert expression is not None and parity(expression, chart.work) == outputs[bit]
        rows.append(expression)
    chart.steps.append(dict(kind='final_output_Clifford_frame', matrix_rows=rows,
                            output_bits=list(output_bits), Toffolis=0, extra_helpers=0))
    chart.work = list(outputs)
    variables = raw + chart.work
    i5, i6, i11 = raw.index(original[5]), raw.index(original[6]), len(raw) + 11
    finish = cb.factor_polynomial(len(variables), True, 1 << i6, [(i5, i6), (i5, i11)])
    assert finish.and_count == 1 and finish.evaluate_factored_functions(variables, FULL) == alloutputs[12]
    chart.steps.append(dict(kind='CCX_new_coordinate', inputs=[hex(v) for v in variables], truth=hex(alloutputs[12]),
                            plan=serialize(finish), Toffolis=1))
    chart.work.append(alloutputs[12]); chart.ands += 1; chart.peak = max(chart.peak, 16)
    reorder = [1 << i for i in range(12)] + [1 << 15, 1 << 12, 1 << 13, 1 << 14]
    assert [parity(r, chart.work) for r in reorder] == alloutputs
    chart.steps.append(dict(kind='final_output_Clifford_frame', matrix_rows=reorder, output_bits=list(range(16)),
                            Toffolis=0, extra_helpers=0))
    new_summaries.append(dict(summaries[-1]))
    assert chart.peak <= cap
    new_tail = sum(s['actual_Toffolis'] for s in new_summaries[K:15])
    report = dict(status='DONE', Toffolis=chart.ands, source_Toffolis=data['Toffolis'], old_tail=old_tail,
                  new_tail=new_tail, tail=[s['actual_Toffolis'] for s in new_summaries[K:15]], peak=chart.peak,
                  seconds=round(time.monotonic() - began, 1))
    if chart.ands <= args.write_if_at_most:
        result = dict(data)
        result.update(loaded_output_masks=[embed(m) for m in loaded] + [1 << 12], Toffolis=chart.ands,
                      work_peak=chart.peak, complete_peak=other + chart.peak,
                      current_work_truths=[hex(v) for v in alloutputs], output_summaries=new_summaries,
                      steps=chart.steps, constructor_variant='loader_v13_tail_resynth_c',
                      work_cap=cap, complete_cap=other + cap, initial_new_zero_owners=cap - len(reusable),
                      constructor='v5_q47' if (mode, cap) == ('second_framed', 20) else 'v2_family',
                      tail_resynth_source=str(args.certificate), tail_resynth_start=K,
                      tail_resynth_seed=args.seed,
                      tail_resynth_source_sha256=hashlib.sha256(Path(args.certificate).read_bytes()).hexdigest(),
                      tail_resynth_tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
        if bank_sha:
            result.update(bank_source_sha256=bank_sha, tail_resynth_bank=str(args.bank))
        Path(args.out).write_text(json.dumps(result, indent=2) + '\n')
        report.update(status='WROTE', out=args.out)
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
