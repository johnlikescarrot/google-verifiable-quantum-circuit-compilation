#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Strict merged DQI decoder builder (D68 merge, ours): Pro 2's eeb4c33e lineage + selected Carbon Design
61/62/63/65/66/67/68 parts. = our strict_d67_builder.py (b4eb4d18, D67) + parts 68A/68B, with every Pro 2, M3 and D67
check kept (Carbon's merged_d68_builder.py replaces Pro 2's verify_return by a shorter copy; this file does not).
D68 additions (18 Nov 2026):
  68A  design68.install(include_68a): finish_outer_seam.outer_closing_with_inverse (61A's) -> outer_closing_with_inverse_d68a
       (full replacement, not a wrapper; also on env.pipeline.P.Seam, which must be the same module).
  68B  design68.install(include_68b): window_transpose_handoff.emit (63A's) -> emit_d68b_wth whose prev_d63_wth closure is
       exactly 63A's emit and D63_mod is the loaded design63; transpose14_window.transpose_tensor stays the WTH module.
  68W  design68.install(enable_q889_adaptivity=True), exactly as Carbon's builder: wraps 62A's phase_quotients12
       (prev_pq12_62a = 62A's object, fallback_pq12 = 62A's own fallback), D67._cond_scale_phase_b (orig_cspb = D67's),
       and inside the 66 runtime binding 66A's owner (d66a_fn = phase_affine_quotient_66a). At Q = 890 68W must be
       inert: recorders on design68's module globals (_get_max_q, _can_hold, masked_mul_karatsuba64) and on
       D67._cond_scale_phase_b must show max_q 890 only, every _can_hold(13) / _can_hold(25) True (=> 62A and 66A
       delegate, no 68W path), every 67B cond-scale-b call with max_helpers >= 11, no 68W_24helper affine row;
       68B: exactly 12 masked_mul_karatsuba64 calls (6 emits x 2 RHS), all with max_helpers 11 (58-T path).
       Recorders are removed on exit and the removal is checked.

Lineage (unchanged, through Pro 2's own pinned configure): V12 + D42 + D50 + D53 + D56 + D60 (all windows 17/14/11),
then, during the one Full.emit, Pro 2's reciprocal-packet binding and affine135 binding.
After Pro 2's configure (and before emission) this builder installs the selected Carbon parts with Carbon's own,
unchanged factory functions, in Carbon's order D61 -> D62 -> D63 -> D65 (D64 is not merged):
  61A  design61.install(include_key_d61b=False): Outer/Finish/Seam converter handoff (Carbon: -149 raw T)
  61B  design61.install(include_key_d61b=True): + Seam.closing and mask_guard.phase_quotients12 (Carbon: -30)
  62A  design62.make_d62a_phase_quotients12 (Carbon: -75)
  62B  design62.make_d62b_merged_fold_pair (Carbon: -24)
  62C  design62.make_d62c_padded_closing (Carbon: -7)
  63A  design63.install: window third-flag handoff (Carbon: -186)
  65A  design65.install: fused n=2..1 base case in transpose14_core.frame (len(B) == 2), converter-only
       (Carbon: -333 vs D64). It replaces Pro 2's map entry core_frame_D56E; its only fallback is the D56E frame.
  66A  design66 runtime binding: phase_affine_quotient (Pro 2's affine135 entry) -> 231-T Karatsuba owner (Carbon: -315)
  66B  design66 runtime binding: reciprocal extraction2068 late_prefix/late_closing, slot 31 only (Carbon: -108; needs 66A)
  67A  design67.install(include_67a): transpose14_core.local (= D60's local) -> local_d67a (Carbon: -45/-48)
  67B  design67.install(include_67b): transpose14_core.frame -> frame_d67b (wraps the 65A frame, falls back to D56E)
Order D61 -> D62 -> D63 -> D65 -> D67 at configure; D66 is bound inside Pro 2's affine context around Full.emit.
Extra checks for the new parts (none of Pro 2's or M3's checks is dropped):
  67A: before install TC.local is D60's local_d60; after, local_d67a whose prev_local closure is that object.
  67B: before install TC.frame is the 65A frame (or D56E without 65A); after, frame_d67b with prev_frame = that
       frame, general_fallback_frame = the D56E frame, TC_mod/STP_mod the live modules, use_67a_in_tail = 67A;
       Pro 2's return check `core_frame_D56E is D56E` is swapped (only that entry) for `is frame_d67b`; the single
       scalar-slot record must be design67's mode.
  66A: inside Pro 2's affine context the entry 66A replaces must be Pro 2's active affine owner on the same object;
       Pro 2's owner must then see 0 calls (affine events and norm-product events empty), 66A 15 calls with targets
       {4: 14, 2: 1} at resident Q 865 (census: 231 T each), 14 with constant, 1 with norm_mask12 (66B) or 15 with
       constant (no 66B); 66B exactly 1 slot-31 call; all replaced objects restored on exit.
62A/62B/62C are assigned exactly as design62.install does, but selectably. Every Carbon file is sha256-pinned.
The installed-function map that Pro 2's binding context checks is regenerated after the Carbon installs, and the
changed map entries must equal the expected set for the selected parts. Only the official kickmix engine is used.
With 65A, Pro 2's return check `core_frame_D56E is the pre-D60 D56E frame` is replaced by the stricter pair
`core_frame_D56E is design65's frame` + `its fallback_frame closure is that same D56E frame`, and the single
scalar-slot record must be design65's (proves D60's scalar_slot never ran); every other Pro 2 check is unchanged.

Usage (from anywhere; ROOT = Pro 2 package root that also holds carbon_d68/v12_seven_pivot_upgrade/):
  python3.13 -B merge_d68/strict_d68_builder.py --parts 61A,63A --check-only --receipt R.json
  python3.13 -B merge_d68/strict_d68_builder.py --parts 61A,63A --census [--probe] --receipt R.json
  python3.13 -B merge_d68/strict_d68_builder.py --parts 61A,63A --out W/raw.kmb.gz --receipt W/receipts/raw.build.json
"""
from contextlib import nullcontext
from collections import Counter
from pathlib import Path
import argparse
import contextlib
import gc
import hashlib
import importlib.util
import inspect
import json
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'agents/width_integration'))
import submitted_d60_packet_affine135_builder as P2  # noqa: E402  (no kickmix import at module level)

Bank, Affine, Hooks = P2.Bank, P2.Affine, P2.Hooks
assert P2.ROOT == ROOT
NOTICE = Path(__file__).read_text().splitlines()[1][2:]
P2_BUILDER = ROOT / 'agents/width_integration/submitted_d60_packet_affine135_builder.py'
P2_BUILDER_SHA = 'e5404bdee5dd83661fd2ba8877816d341b853480d7e385f7b5d236b2bffd092f'
CARBON = ROOT / 'carbon_d68/v12_seven_pivot_upgrade'
CARBON_PINS = {
    'design61_outer_finish_seam_upgrade': '0db9bd21afc209f7d841ccb579c364908294503eb077d6652c3f6a5ccd76d71d',
    'design62_trace_puncture_fold_upgrade': '0ad01b7d598a589c18a29363a3810eba9b90ebeb809f8a7b106ca2fd2f20d5f2',
    'design63_wth_retained_flags_upgrade': '91f1f8c99fb8e8c348f7f69c594f591d4d45010bee87785927ef418fb50e99a0',
    'design65_fused_slot21_converter_upgrade': '3b63cabbf679c0233bb183d02849fad3b7caabb63e5ab92c6bd8277295b8b043',
    'design66_packet_karatsuba_affine_slot31_upgrade': '4768852de27928c7df792096d3ea02133673fb34a9ba0db2559a9332ebfe2bc8',
    'design67_converter_phase63_unscaled_a2_upgrade': '1f30434b686e0f61e03a4100c18164dc3626349d92591eba712a310f8bd947c4',
    'design68_seam_wth_q889_upgrade': '6d4b4e48e5a9e6378e17714accb3df7f89c9f697e567d08595a2e55b5556a184',
    # Shared with Pro 2's pins (checked again here, byte-identical copies in Carbon's D65 zip):
    'design60_general_gap_converter_upgrade': '8850301c0787e926a8328af53a682c90f12442093f1f6cb3e16c97a932ad7e54',
    'design56_key_padding_window_upgrade': '958f7fd9995cdf659fc45b0d69e865b0ab86488a1b4f78b5388694959f64b4c4',
}
D65_MODULE = 'design65_fused_slot21_converter_upgrade'
D65_SCALAR_MODE = 'd65_fused_lean_gamma_n2_n1'
D66_MODULE = 'design66_packet_karatsuba_affine_slot31_upgrade'
D67_MODULE = 'design67_converter_phase63_unscaled_a2_upgrade'
D67_SCALAR_MODE = 'd67_unscaled_a2_lean_gamma_n2_n1'
D68_MODULE = 'design68_seam_wth_q889_upgrade'
PARTS = ('61A', '61B', '62A', '62B', '62C', '63A', '65A', '66A', '66B', '67A', '67B', '68A', '68B')
# Pro 2 installed-function map entries each part is allowed (and required) to change.
MAP_CHANGES = {
    '61A': set(), '61B': set(), '62A': set(),
    '62B': {'fold_forward_D56C', 'fold_closing_D56C'},
    '62C': {'padding_closing_D56A'},
    '63A': {'transpose_window_D56B', 'transpose_alias_D56B', 'final_window_D56D', 'window_alias_D56D'},
    '65A': {'core_frame_D56E'},
    '66A': set(), '66B': set(),  # runtime bindings inside Pro 2's affine context (checked after emission)
    '67A': {'core_local_D56F'},
    '67B': {'core_frame_D56E'},
    '68A': set(),
    '68B': {'transpose_window_D56B', 'transpose_alias_D56B'},  # already changed by 63A; 68B must wrap 63A's emit
}
PRO2_RAW_T = 364805


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load_carbon(name):
    path = CARBON / f'{name}.py'
    assert sha(path) == CARBON_PINS[name], name
    assert name not in sys.modules, name
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def other_sites(env):
    """Functions that Carbon parts replace but that are not in Pro 2's installed-function map."""
    m = {name: importlib.import_module(name) for name in (
        'transpose_handoff_outer', 'projective_finish_infinity3', 'finish_outer_seam', 'reopen_repeated_seam_shared',
        'quotient_phase84_mask_guard', 'two_endpoint_fold_lowspace')}
    return {
        'outer_emit_prefix_61A': (m['transpose_handoff_outer'], 'emit_prefix'),
        'finish_emit_prefix_61A': (m['projective_finish_infinity3'], 'emit_prefix'),
        'finish_emit_closing_61A': (m['projective_finish_infinity3'], 'emit_closing'),
        'finish_emit_closing_keep_inverse_61A': (m['projective_finish_infinity3'], 'emit_closing_keep_inverse'),
        'seam_outer_closing_with_inverse_61A': (m['finish_outer_seam'], 'outer_closing_with_inverse'),
        'key_seam_closing_61B1': (m['reopen_repeated_seam_shared'], 'closing'),
        'mask_guard_phase_quotients12_61B2_62A': (m['quotient_phase84_mask_guard'], 'phase_quotients12'),
        'fold_lowspace_forward_62B': (m['two_endpoint_fold_lowspace'], 'forward'),
        'fold_lowspace_closing_62B': (m['two_endpoint_fold_lowspace'], 'closing'),
    }


OTHER_CHANGES = {
    '61A': {'outer_emit_prefix_61A', 'finish_emit_prefix_61A', 'finish_emit_closing_61A',
            'finish_emit_closing_keep_inverse_61A', 'seam_outer_closing_with_inverse_61A'},
    '61B': {'key_seam_closing_61B1', 'mask_guard_phase_quotients12_61B2_62A'},
    '62A': {'mask_guard_phase_quotients12_61B2_62A'},
    '62B': {'fold_lowspace_forward_62B', 'fold_lowspace_closing_62B'},
    '62C': set(), '63A': set(), '65A': set(), '66A': set(), '66B': set(), '67A': set(), '67B': set(),
    '68A': {'seam_outer_closing_with_inverse_61A'},  # already changed by 61A; 68A must replace 61A's object
    '68B': set(),
}


PRO4 = ROOT / 'pro4_parts'
PRO4_PINS = {
    'designp4a_endpoint_width': '9bc23cd14055ee901e24370e655e537acbd4add329bfc34d02f357defb0b9201',
    'designp4b_coupled_norm_inverse': 'caf437822aeeedd32674048bb52ffae05139eba581bed057942c71bf49b14c4a',
    'designp4c_padding_prefix_width': '2e110b5daefca39e36ca90d8f178593b323f0a85b686ee4d8ea75c46ae37b213',
    'designp4d_early_padding_return': 'e473d22432dd5f7dacb7673069a315206b80d6f18be0802932961a9a0c21f339',
    'designp4e_first3_bank_width': '6f019290a61959505daf964d532592abfd025c59b1b57de36fc3dd794bc2ecf3',
    'designp4f_first3_bit_loan': 'f29107ec3d6e542130e0f54abea7ebe99619eb2c0930d7235b94be9d15818f9e',
    'designp4g_scalar_return_width': '81e72581679d1ba81a7f928e275e6ccc2f18df8ec636046833c9581d2ea0f4dd',
    'designp4h_clean_tail_prefix': 'fc5fceaa6ecc224031d5d98d1c7b263b36cbc4a115119a3b63271d5c46769143',
    'designp4i_first3_asymmetric_width': 'ba08997018df883ffd3dd843ab268319de3779399d5967d570273e38d6572930',
    'designp4j_gold_scan_cache': 'e06fc345473906ec2e0d893bf24e8b6628fdbdf9ca6050a6ca42c0499fa43ef2',
    'designp4k_global_gold_scan_cache': '0a7a2881a0e2dd8a0a8e617c17487cfeb778315f68ff96627640880ad5cbe48d',
    'designp4l_rank10_gold_scan_cache': '59d6b53cb8faf4b4f27ebd0e92b3e24b549bab3baac21421afab465b0e6e3bd6',
}
P4_PARTS = ('P4A', 'P4B', 'P4C', 'P4D', 'P4E', 'P4F', 'P4G', 'P4H', 'P4I', 'P4J', 'P4K', 'P4L')
PARTS += P4_PARTS
MAP_CHANGES.update(dict.fromkeys(P4_PARTS, frozenset()))
OTHER_CHANGES.update(dict.fromkeys(P4_PARTS, frozenset()))


def load_pro4(name):
    path = PRO4 / f'{name}.py'
    assert sha(path) == PRO4_PINS[name], (name, sha(path), PRO4_PINS[name])
    assert name not in sys.modules, name
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


PRO4_PINS['designp4m_end_mask_scan_cache'] = 'b2baacb28595b905e932be148ccffa5cb1334e867a1fa1240bbe5515c34e0002'
PARTS += ('P4M',)
MAP_CHANGES['P4M'] = set()
OTHER_CHANGES['P4M'] = set()


from contextlib import contextmanager
@contextmanager
def p4m_owner_trace(env):
    """Count the actual calls across the independently pinned cell boundary."""
    if 'P4M' not in env.merge_modules:
        yield None
        return
    import types
    mod = env.merge_modules['P4M']
    provider = env.pipeline.Adaptive
    bound = provider.emit_scan
    fn = getattr(bound, '__func__', bound)
    install_code = mod.install.__wrapped__.__code__
    emitted_codes = [v for v in install_code.co_consts if isinstance(v, types.CodeType) and v.co_name == 'emit']
    assert len(emitted_codes) == 1 and fn.__code__ is emitted_codes[0]
    state = inspect.getclosurevars(fn).nonlocals
    assert state['original_emit'].__func__.__module__ == 'three_pivot_mode'
    assert state['original_point'] is provider.OriginalScan.point_cell
    assert mod.Gold.cell is mod.ending_mask_cell and sha(mod.__file__) == PRO4_PINS['designp4m_end_mask_scan_cache']
    pinned = mod.Gold.cell
    original_point = state['original_point']
    trace = {'ending':0, 'ordinary_cache':0}
    def observed(builder, d, k, mask, ladder, *, caches, target_cache=None):
        assert provider.emit_scan is bound
        assert provider.OriginalScan.point_cell.__func__ is mod.Schedule.point_cell
        trace['ending' if target_cache is not None else 'ordinary_cache'] += 1
        return pinned(builder, d, k, mask, ladder, caches=caches, target_cache=target_cache)
    mod.Gold.cell = observed
    try:
        yield trace
        assert trace == {'ending':256, 'ordinary_cache':3768}, trace
    finally:
        assert mod.Gold.cell is observed
        mod.Gold.cell = pinned
        assert provider.OriginalScan.point_cell is original_point

@contextmanager
def p4n_owner_trace(env):
    """Count the actual calls across the independently pinned cell boundary."""
    if 'P4N' not in env.merge_modules:
        yield None
        return
    import types
    mod = env.merge_modules['P4N']
    provider = env.pipeline.Adaptive
    bound = provider.emit_scan
    fn = getattr(bound, '__func__', bound)
    install_code = mod.install.__wrapped__.__code__
    emitted_codes = [v for v in install_code.co_consts if isinstance(v, types.CodeType) and v.co_name == 'emit']
    assert len(emitted_codes) == 1 and fn.__code__ is emitted_codes[0]
    state = inspect.getclosurevars(fn).nonlocals
    assert state['original_emit'].__func__.__module__ == 'three_pivot_mode'
    assert state['original_point'] is provider.OriginalScan.point_cell
    assert mod.Gold.cell is mod.ending_mask_cell and sha(mod.__file__) == PRO4_PINS['designp4n_skip_gold_recovery']
    pinned = mod.Gold.cell
    original_point = state['original_point']
    trace = {'ending':0, 'ordinary_cache':0}
    def observed(builder, d, k, mask, ladder, *, caches, target_cache=None):
        assert provider.emit_scan is bound
        assert provider.OriginalScan.point_cell.__func__ is mod.Schedule.point_cell
        trace['ending' if target_cache is not None else 'ordinary_cache'] += 1
        return pinned(builder, d, k, mask, ladder, caches=caches, target_cache=target_cache)
    actual_cell = mod.cell
    paid = {'ending':0, 'ordinary':0}
    def observe_full(builder, d, k, mask, ladder, *, caches, target_cache=None):
        paid['ending' if target_cache is not None else 'ordinary'] += 1
        return actual_cell(builder,d,k,mask,ladder,caches=caches,target_cache=target_cache)
    mod.cell = observe_full
    mod.Gold.cell = observed
    try:
        yield trace
        assert trace == {'ending':256, 'ordinary_cache':3768}, trace
        assert paid == {'ending':256,'ordinary':3932}, paid
        trace['extra_recovery_cells']=paid['ordinary']-trace['ordinary_cache']
    finally:
        assert mod.cell is observe_full
        mod.cell=actual_cell
        assert mod.Gold.cell is observed
        mod.Gold.cell = pinned
        assert provider.OriginalScan.point_cell is original_point

@contextmanager
def p4o_owner_trace(env):
    """Count the actual calls across the independently pinned cell boundary."""
    if 'P4O' not in env.merge_modules:
        yield None
        return
    import types
    mod = env.merge_modules['P4O']
    provider = env.pipeline.Adaptive
    bound = provider.emit_scan
    fn = getattr(bound, '__func__', bound)
    install_code = mod.install.__wrapped__.__code__
    emitted_codes = [v for v in install_code.co_consts if isinstance(v, types.CodeType) and v.co_name == 'emit']
    assert len(emitted_codes) == 1 and fn.__code__ is emitted_codes[0]
    state = inspect.getclosurevars(fn).nonlocals
    assert state['original_emit'].__func__.__module__ == 'three_pivot_mode'
    assert state['original_point'] is provider.OriginalScan.point_cell
    assert mod.Gold.cell is mod.ending_mask_cell and sha(mod.__file__) == PRO4_PINS['designp4o_parallel_gold_ends']
    pinned = mod.Gold.cell
    original_point = state['original_point']
    trace = {'ending':0, 'ordinary_cache':0}
    def observed(builder, d, k, mask, ladder, *, caches, target_cache=None):
        assert provider.emit_scan is bound
        assert provider.OriginalScan.point_cell.__func__ is mod.Schedule.point_cell
        trace['ending' if target_cache is not None else 'ordinary_cache'] += 1
        return pinned(builder, d, k, mask, ladder, caches=caches, target_cache=target_cache)
    actual_cell = mod.cell
    paid = {'ending':0, 'ordinary':0}
    def observe_full(builder, d, k, mask, ladder, *, caches, target_cache=None):
        paid['ending' if target_cache is not None else 'ordinary'] += 1
        return actual_cell(builder,d,k,mask,ladder,caches=caches,target_cache=target_cache)
    mod.cell = observe_full
    mod.Gold.cell = observed
    try:
        yield trace
        assert trace == {'ending':256, 'ordinary_cache':3768}, trace
        assert paid == {'ending':256,'ordinary':3932}, paid
        trace['extra_recovery_cells']=paid['ordinary']-trace['ordinary_cache']
    finally:
        assert mod.cell is observe_full
        mod.cell=actual_cell
        assert mod.Gold.cell is observed
        mod.Gold.cell = pinned
        assert provider.OriginalScan.point_cell is original_point


PRO4_PINS['designp4n_skip_gold_recovery'] = '2614ab379305f5597021105dc0c081cc517a2c6113ab31ab35c8f4d5c4429258'
PARTS += ('P4N',)
MAP_CHANGES['P4N']=set()
OTHER_CHANGES['P4N']=set()


PRO4_PINS['designp4o_parallel_gold_ends']='c22d2f464744e0f6d11a390be92cdcf154a418e7910c3bde1f3d9dd464639a2d'
PARTS+=('P4O',)
MAP_CHANGES['P4O']=set()
OTHER_CHANGES['P4O']=set()


@contextmanager
def p4p_observer(env):
    module=env.merge_modules.get('P4P')
    if module is None:
        yield None
        return
    original=module.repay_graph
    record=dict(calls=0,peak_Q=0,restored=False)
    def watched(builder,source,inverse,masks):
        assert len(source)==len(inverse)==len(masks)==6
        assert len(set(source)|set(inverse))==12 and len(set(masks))==6
        before=builder.num_allocated_qubits
        T=getattr(builder,'T',None)
        result=original(builder,source,inverse,masks)
        assert builder.num_allocated_qubits==before-6
        if T is not None:
            assert builder.T==T
        record['calls']+=1
        record['peak_Q']=max(before,record['peak_Q'])
        return result
    module.repay_graph=watched
    try:
        yield record
    finally:
        assert module.repay_graph is watched
        module.repay_graph=original
        record['restored']=True

@contextmanager
def p4p_ordinary_context(env,part,base):
    with p4p_observer(env) as observed, part as binding, base as original:
        yield observed,binding,original
PRO4_PINS['designp4p_inverse_graph_erasure']='01652bfd12d895d8bb7cd28461bd5d8d42aa87f4c6c0ac1e3decbc4d95fd9362'
PARTS+=('P4P',)
MAP_CHANGES['P4P']=set()
OTHER_CHANGES['P4P']=set()


@contextmanager
def p4q_padded_context(env,part,base):
    owner=env.merge_modules.get('P4Q')
    if owner is None:
        with p4p_ordinary_context(env,part,base) as old:
            yield (None,None,*old)
        return
    graph=env.merge_modules.get('P4P') or load_pro4('designp4p_inverse_graph_erasure')
    saved=owner.graph_call
    trace=dict(slots=[],peak_Q=0,restored=False)
    def observe(impl,b,source,inverse,masks,slot):
        before=b.num_allocated_qubits;T=getattr(b,'T',None)
        assert len(set(source)|set(inverse))==12 and len(set(masks))==6
        result=saved(impl,b,source,inverse,masks,slot)
        assert b.num_allocated_qubits==before-6
        if T is not None:assert b.T==T
        trace['slots'].append(slot);trace['peak_Q']=max(before,trace['peak_Q'])
        return result
    owner.graph_call=observe
    try:
        with owner.install(env.merge_modules['P4D'],graph,PRO4_PINS['designp4q_padded_inverse_graph']) as binding, p4p_ordinary_context(env,part,base) as old:
            yield (trace,binding,*old)
    finally:
        assert owner.graph_call is observe
        owner.graph_call=saved
        trace['restored']=True

PRO4_PINS['designp4q_padded_inverse_graph']='6209a201133aecbe5ae71e6ff068b39b9e98d94c1b7d6922c1e5574a9bc63a7b'
PARTS+=('P4Q',)
MAP_CHANGES['P4Q']=set()
OTHER_CHANGES['P4Q']=set()


@contextmanager
def p4r_first3_context(env,part,base):
    owner=env.merge_modules.get('P4R')
    with p4q_padded_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        graph=sys.modules.get('designp4p_inverse_graph_erasure') or load_pro4('designp4p_inverse_graph_erasure')
        saved=owner.graph_call;trace=dict(entries=[],restored=False)
        def observed(implementation,b,x,y,m):
            before=b.num_allocated_qubits;T=getattr(b,'T',None)
            assert len(set(x)|set(y))==12 and len(set(m))==6
            result=saved(implementation,b,x,y,m)
            assert b.num_allocated_qubits==before
            if T is not None:assert b.T==T
            trace['entries'].append(before)
            return result
        owner.graph_call=observed
        try:
            with owner.install(env.key,graph,PRO4_PINS['designp4r_first3_child_phase']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert owner.graph_call is observed
            owner.graph_call=saved;trace['restored']=True

PRO4_PINS['designp4r_first3_child_phase']='20d98a47a1be95f71fc7719af030d72549fb9f83cd4ec890eecb950ab33d4ac9'
PARTS+=('P4R',)
MAP_CHANGES['P4R']=set()
OTHER_CHANGES['P4R']=set()


@contextmanager
def p4s_endpoint_context(env,part,base):
    owner=env.merge_modules.get('P4S')
    with p4r_first3_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        adapter=sys.modules.get('designp4g_scalar_return_width') or load_pro4('designp4g_scalar_return_width')
        saved=owner.graph_call;trace=dict(entries=[],restored=False)
        def observed(b,x,y,m):
            before=b.num_allocated_qubits;T=getattr(b,'T',None)
            assert len(set(x)|set(y))==24 and len(set(m))==12
            result=saved(b,x,y,m)
            assert b.num_allocated_qubits==before
            if T is not None:assert b.T==T
            trace['entries'].append(before)
            return result
        owner.graph_call=observed
        try:
            with owner.install(env.key,adapter,PRO4_PINS['designp4s_endpoint_inverse_graph']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert owner.graph_call is observed
            owner.graph_call=saved;trace['restored']=True

PRO4_PINS['designp4s_endpoint_inverse_graph']='3ed2722e3193a7bb7a3a4785179ad18e6d32afdf23d8fd9e7053ee8bf8258b70'
PARTS+=('P4S',)
MAP_CHANGES['P4S']=set()
OTHER_CHANGES['P4S']=set()


@contextmanager
def p4t_query_context(env,part,base):
    owner=env.merge_modules.get('P4T')
    with p4s_endpoint_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P;old=partial.accumulate_product
        trace=dict(rows=[],restored=False)
        def observed(b,left,right,target,terms):
            frame=sys._getframe(1)
            assert frame.f_code is partial.pair_query.__code__
            h=frame.f_locals['h'];q=partial.F.invert(h) if h else None
            if q not in owner.WITNESSES:return old(b,left,right,target,terms)
            before=b.num_allocated_qubits;raw=getattr(b,'T',None)
            assert len(left)==len(right)==24 and len(target)==48 and len(terms)==183
            result=old(b,left,right,target,terms)
            assert before==b.num_allocated_qubits
            if raw is not None:assert b.T-raw==len(terms)
            trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),T=len(terms),entry_live=before))
            return result
        partial.accumulate_product=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4t_lifted_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.accumulate_product is observed
            partial.accumulate_product=old;trace['restored']=True

PRO4_PINS['designp4t_lifted_query']='a5fe106083e2ed4df55525e4f4627979b1bf242242e8d135d43ea8acb2cfdbf9'
PARTS+=('P4T',)
MAP_CHANGES['P4T']=set()
OTHER_CHANGES['P4T']=set()


@contextmanager
def p4u_query_context(env,part,base):
    owner=env.merge_modules.get('P4U')
    with p4t_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P;old=partial.node_view;open_call={};trace=dict(rows=[],restored=False)
        factory=sys.modules.get('designp4t_lifted_query') or load_pro4('designp4t_lifted_query')
        def observed(b,word,node):
            frame=sys._getframe(1)
            if frame.f_code is not partial.pair_query.__code__:return old(b,word,node)
            h=frame.f_locals['h'];q=partial.F.invert(h) if h else None
            if q not in owner.WITNESSES:return old(b,word,node)
            raw=getattr(b,'T',None);live=b.num_allocated_qubits;ident=id(frame)
            if ident not in open_call:
                open_call[ident]=(raw,live)
                return old(b,word,node)
            old_raw,old_live=open_call.pop(ident)
            res=old(b,word,node)
            assert live==old_live==b.num_allocated_qubits
            if raw is not None:assert b.T==raw==old_raw+183
            trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=live,
                                      observed_raw=None if raw is None else raw-old_raw))
            return res
        partial.node_view=observed
        try:
            with owner.install(env.key,factory,PRO4_PINS['designp4u_lifted_connections']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.node_view is observed and not open_call
            partial.node_view=old;trace['restored']=True

PRO4_PINS['designp4u_lifted_connections']='972b73b143ab3c026aa12240faea2e159bb15397d597998dbecb43d2e49c15a5'
PARTS+=('P4U',)
MAP_CHANGES['P4U']=set()
OTHER_CHANGES['P4U']=set()


@contextmanager
def p4v_endpoint_context(env,part,base):
    owner=env.merge_modules.get('P4V')
    with p4u_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        adapter=sys.modules.get('designp4s_endpoint_inverse_graph') or load_pro4('designp4s_endpoint_inverse_graph')
        saved=owner.graph_call;trace=dict(entries=[],restored=False)
        def observed(b,x,y,m,certificate):
            before=b.num_allocated_qubits;T=getattr(b,'T',None)
            assert len(set(x)|set(y))==24 and len(set(m))==12
            assert certificate is adapter
            result=saved(b,x,y,m,certificate)
            assert b.num_allocated_qubits==before
            if T is not None:assert b.T==T
            trace['entries'].append(before)
            return result
        owner.graph_call=observed
        try:
            with owner.install(env.key,adapter,PRO4_PINS['designp4v_last_seed_graph']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert owner.graph_call is observed
            owner.graph_call=saved;trace['restored']=True

PRO4_PINS['designp4v_last_seed_graph']='6f43ff5ad7eba20ea51a314894a14396d97b10b7c76ee48dd3f8886d72208cfd'
PARTS+=('P4V',)
MAP_CHANGES['P4V']=set()
OTHER_CHANGES['P4V']=set()


@contextmanager
def p4w_query_context(env,part,base):
    owner=env.merge_modules.get('P4W')
    with p4v_endpoint_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==183)
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4w_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4w_elliptic_query']='b60037f5d96cbcf03314892f50927b7ad248ba73bd806dfdcfa662f53144ff96'
PARTS+=('P4W',)
MAP_CHANGES['P4W']=set()
OTHER_CHANGES['P4W']=set()


@contextmanager
def p4x_query_context(env,part,base):
    owner=env.merge_modules.get('P4X')
    with p4w_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4x_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4x_elliptic_query']='8c53d8690f8332f27343dcd1e5ef7f328bffe0ae54639c4223ff71234e28695c'
PARTS+=('P4X',)
MAP_CHANGES['P4X']=set()
OTHER_CHANGES['P4X']=set()


@contextmanager
def p4y_query_context(env,part,base):
    owner=env.merge_modules.get('P4Y')
    with p4x_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4y_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4y_elliptic_query']='cc76e977488fe983de85d0e32b314d25c81aa1fde0d1075faf925c6e7c056874'
PARTS+=('P4Y',)
MAP_CHANGES['P4Y']=set()
OTHER_CHANGES['P4Y']=set()


@contextmanager
def p4z_query_context(env,part,base):
    owner=env.merge_modules.get('P4Z')
    with p4y_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4z_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4z_elliptic_query']='f3b53919fb4f8529e3581cbf1a81320c07c5496f036ea07c41a098cd0c688368'
PARTS+=('P4Z',)
MAP_CHANGES['P4Z']=set()
OTHER_CHANGES['P4Z']=set()


@contextmanager
def p4ac_query_context(env,part,base):
    owner=env.merge_modules.get('P4AC')
    with p4z_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4ac_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4ac_elliptic_query']='d481f7a978d2b30cf12e3d976e5c9dfa6d8801549eafa5b882cbbb1a2c3ae0c9'
PARTS+=('P4AC',)
MAP_CHANGES['P4AC']=set()
OTHER_CHANGES['P4AC']=set()


@contextmanager
def p4ad_prefix_context(env,part,base):
    owner=env.merge_modules.get('P4AD')
    with p4ac_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        emit=owner.measured_toggle
        settle=owner.return_mask
        trace=dict(entries=[],linked=0,restored=False)
        opened=set()
        def observed(b,word,flag):
            before=b.num_allocated_qubits
            raw=getattr(b,'T',None)
            assert len(set([*word,flag]))==4
            result=emit(b,word,flag)
            assert b.num_allocated_qubits==before
            assert raw is None or b.T==raw+1
            assert len(result)==1 and result[0] not in opened
            opened.add(result[0]);trace['entries'].append(before)
            return result
        def linked(b,measured,original):
            assert measured[0] in opened and original[0] not in opened
            before=b.num_allocated_qubits
            raw=getattr(b,'T',None)
            out=settle(b,measured,original)
            assert b.num_allocated_qubits==before and (raw is None or raw==b.T)
            opened.remove(measured[0]);trace['linked']+=1
            return out
        owner.measured_toggle=observed;owner.return_mask=linked
        try:
            with owner.install(env.key,PRO4_PINS['designp4ad_prefix_flag_refit']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert owner.measured_toggle is observed and owner.return_mask is linked
            owner.measured_toggle=emit;owner.return_mask=settle
            trace['restored']=True
        assert not opened

PRO4_PINS['designp4ad_prefix_flag_refit']='533a1ad5b41b8301a7a85ac68b1f67b9987e7ed509a647400a5bd54b7cd420ab'
PARTS+=('P4AD',)
MAP_CHANGES['P4AD']=set()
OTHER_CHANGES['P4AD']=set()


@contextmanager
def p4ae_terminal_context(env,part,base):
    owner=env.merge_modules.get('P4AE')
    with p4ad_prefix_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        helper=env.merge_modules.get('P4AD') or load_pro4('designp4ad_prefix_flag_refit')
        leaf=owner.terminal_toggle;receiver=owner.terminal_record
        trace=dict(entries=[],endpoints=[],restored=False)
        active=[]
        def observed(b,word,flag,provider):
            assert not active and provider is helper and len(set([*word,flag]))==4
            live=b.num_allocated_qubits;raw=getattr(b,'T',None)
            result=leaf(b,word,flag,provider)
            assert b.num_allocated_qubits==live and (raw is None or b.T==raw+1)
            assert len(result)==1
            active.append(result[0]);trace['entries'].append(live)
            return result
        def linked(b,outcome,old,provider):
            assert active==[outcome[0]] and old[0]!=outcome[0] and provider is helper
            live=b.num_allocated_qubits;raw=getattr(b,'T',None)
            result=receiver(b,outcome,old,provider)
            assert b.num_allocated_qubits==live and (raw is None or raw==b.T)
            active.clear();trace['endpoints'].append(live)
            return result
        owner.terminal_toggle=observed;owner.terminal_record=linked
        try:
            with owner.install(env.key,helper,PRO4_PINS['designp4ae_endpoint_flag_refit']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert owner.terminal_toggle is observed and owner.terminal_record is linked
            owner.terminal_toggle=leaf;owner.terminal_record=receiver;trace['restored']=True
        assert not active

PRO4_PINS['designp4ae_endpoint_flag_refit']='5f80eaad5c36556b88343f422e6c7d79d962aaa8ee07133bc8b3d08e31aade0d'
PARTS+=('P4AE',)
MAP_CHANGES['P4AE']=set()
OTHER_CHANGES['P4AE']=set()


@contextmanager
def p4af_query_context(env,part,base):
    owner=env.merge_modules.get('P4AF')
    with p4ae_terminal_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4af_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4af_elliptic_query']='8a884b64e80fd5e0df242f18bf3e7fd2faff53c120745b287f495695685ce6de'
PARTS+=('P4AF',)
MAP_CHANGES['P4AF']=set()
OTHER_CHANGES['P4AF']=set()


@contextmanager
def p4ag_query_context(env,part,base):
    owner=env.merge_modules.get('P4AG')
    with p4af_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4ag_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4ag_elliptic_query']='53355de87214ec268f7cccf24596fe722356ba69e879a13aae6fb95d78eaf3c9'
PARTS+=('P4AG',)
MAP_CHANGES['P4AG']=set()
OTHER_CHANGES['P4AG']=set()


@contextmanager
def p4ah_query_context(env,part,base):
    owner=env.merge_modules.get('P4AH')
    with p4ag_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4ah_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4ah_elliptic_query']='2bac425865322bd37adaa00acfd92a29307b42e52494c878c82513e6b6b32679'
PARTS+=('P4AH',)
MAP_CHANGES['P4AH']=set()
OTHER_CHANGES['P4AH']=set()

PRO4_PINS['designp4ai_pro2_banked']='afb620b9a9fd3f74f5b80bda6fa37714a3f081fc8a76c99778c8da09cb9dab20'
PRO4_PINS['designp4ai_conditional_scale_phase']='2368193afcf39be8794bedaebacc23db242bf31d4168a55a53d529344661cf98'
PRO4_PINS['designp4ai_masked_tensor_product']='ccc840ea04f3d4d7a34f4f23f3fac1b490afcf85af9740f24ebe8e331e69513c'
PARTS+=('P4AI',)
MAP_CHANGES['P4AI']=set()
OTHER_CHANGES['P4AI']=set()


@contextmanager
def p4aj_query_context(env,part,base):
    owner=env.merge_modules.get('P4AJ')
    with p4ah_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4aj_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4aj_elliptic_query']='94ebe35363b4197bfe7048b399b12fd8b4eced02ff78180c6ed58e992c4bc365'
PARTS+=('P4AJ',)
MAP_CHANGES['P4AJ']=set()
OTHER_CHANGES['P4AJ']=set()


@contextmanager
def p4ak_query_context(env,part,base):
    owner=env.merge_modules.get('P4AK')
    with p4aj_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4ak_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4ak_elliptic_query']='f33a8b2503774687accb388d23fe043abc67712ec0eab324bc7f72ba52dbdf62'
PARTS+=('P4AK',)
MAP_CHANGES['P4AK']=set()
OTHER_CHANGES['P4AK']=set()


@contextmanager
def p4al_query_context(env,part,base):
    owner=env.merge_modules.get('P4AL')
    with p4ak_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4al_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4al_elliptic_query']='934c809360efe504d798dd4824028e549c3fdf65c4ce006f086bd96aa918209f'
PARTS+=('P4AL',)
MAP_CHANGES['P4AL']=set()
OTHER_CHANGES['P4AL']=set()


@contextmanager
def p4am_query_context(env,part,base):
    owner=env.merge_modules.get('P4AM')
    with p4al_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4am_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4am_elliptic_query']='bded5688bfe8914c3fed3d8b3616c765887215cbda6f6b226673319520c61bc4'
PARTS+=('P4AM',)
MAP_CHANGES['P4AM']=set()
OTHER_CHANGES['P4AM']=set()


@contextmanager
def p4ap_query_context(env,part,base):
    owner=env.merge_modules.get('P4AP')
    with p4am_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4ap_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4ap_elliptic_query']='5a37bb0d2ed98903da4645ee7c085efade9b033f97d7a83acc578ac247f4181e'
PARTS+=('P4AP',)
MAP_CHANGES['P4AP']=set()
OTHER_CHANGES['P4AP']=set()


@contextmanager
def p4aq_query_context(env,part,base):
    owner=env.merge_modules.get('P4AQ')
    with p4ap_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4aq_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4aq_elliptic_query']='40445c2f504299a3c42f7b25057995069e2fb663859544d7b49c372bce947630'
PARTS+=('P4AQ',)
MAP_CHANGES['P4AQ']=set()
OTHER_CHANGES['P4AQ']=set()


@contextmanager
def p4ar_query_context(env,part,base):
    owner=env.merge_modules.get('P4AR')
    with p4aq_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4ar_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4ar_elliptic_query']='8b37a08fa093bd64cc23016fd58e2869534cd822dc7a7967967f1f1bb9fd0912'
PARTS+=('P4AR',)
MAP_CHANGES['P4AR']=set()
OTHER_CHANGES['P4AR']=set()


@contextmanager
def p4at_query_context(env,part,base):
    owner=env.merge_modules.get('P4AT')
    with p4ar_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4at_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4at_elliptic_query']='21b4139be3d910064a244b7c991a50a5d87c55d6f5bcc0ed4596dc7811e64624'
PARTS+=('P4AT',)
MAP_CHANGES['P4AT']=set()
OTHER_CHANGES['P4AT']=set()


@contextmanager
def p4av_query_context(env,part,base):
    owner=env.merge_modules.get('P4AV')
    with p4at_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4av_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4av_elliptic_query']='a1d7b9eaa49695bb0744949856376f02e3dfcc9c299331cc43b23bf88c550dac'
PARTS+=('P4AV',)
MAP_CHANGES['P4AV']=set()
OTHER_CHANGES['P4AV']=set()


@contextmanager
def p4az_query_context(env,part,base):
    owner=env.merge_modules.get('P4AZ')
    with p4av_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4az_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4az_elliptic_query']='a2897fe3eaf6619be6672b7bd7aaaf095d0d66e135294bc4591e5ac802815d64'
PARTS+=('P4AZ',)
MAP_CHANGES['P4AZ']=set()
OTHER_CHANGES['P4AZ']=set()


@contextmanager
def p4ba_query_context(env,part,base):
    owner=env.merge_modules.get('P4BA')
    with p4az_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4ba_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4ba_elliptic_query']='796ff7ddf8e2c15b973feb38baf0775e32731d742b70955fdbb469a6ad936fee'
PARTS+=('P4BA',)
MAP_CHANGES['P4BA']=set()
OTHER_CHANGES['P4BA']=set()


@contextmanager
def p4bb_query_context(env,part,base):
    owner=env.merge_modules.get('P4BB')
    with p4ba_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4bb_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4bb_elliptic_query']='cb874a03e6bbdedc056691f410b9dc15030b3cc582a5fe7d21e9431ba8d6d652'
PARTS+=('P4BB',)
MAP_CHANGES['P4BB']=set()
OTHER_CHANGES['P4BB']=set()


@contextmanager
def p4bc_query_context(env,part,base):
    owner=env.merge_modules.get('P4BC')
    with p4bb_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4bc_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4bc_elliptic_query']='5f6e3dd84aabfd88c03dfc0a2f3c0533decccb180889104766b412c9a9160752'
PARTS+=('P4BC',)
MAP_CHANGES['P4BC']=set()
OTHER_CHANGES['P4BC']=set()


@contextmanager
def p4be_query_context(env,part,base):
    owner=env.merge_modules.get('P4BE')
    with p4bc_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4be_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4be_elliptic_query']='14ad7d1ab92b67dec853894769561716ab291255d2d16c423da7f6af736933f1'
PARTS+=('P4BE',)
MAP_CHANGES['P4BE']=set()
OTHER_CHANGES['P4BE']=set()


@contextmanager
def p4bh_query_context(env,part,base):
    owner=env.merge_modules.get('P4BH')
    with p4be_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4bh_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4bh_elliptic_query']='7537ec008ae21a3102d6d672b5a67df336a33555b6ca52138dc82b85a59391d2'
PARTS+=('P4BH',)
MAP_CHANGES['P4BH']=set()
OTHER_CHANGES['P4BH']=set()


@contextmanager
def p4bi_query_context(env,part,base):
    owner=env.merge_modules.get('P4BI')
    with p4bh_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4bi_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4bi_elliptic_query']='155e10189289c56030f5253b066bd1b544262b358cb7720156ef1af4e268ff0e'
PARTS+=('P4BI',)
MAP_CHANGES['P4BI']=set()
OTHER_CHANGES['P4BI']=set()


@contextmanager
def p4bj_query_context(env,part,base):
    owner=env.merge_modules.get('P4BJ')
    with p4bi_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4bj_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4bj_elliptic_query']='7aaf973185c5666b25e8d69354c28224374b1ff00009b18de2d1d833c2870233'
PARTS+=('P4BJ',)
MAP_CHANGES['P4BJ']=set()
OTHER_CHANGES['P4BJ']=set()


@contextmanager
def p4bo_query_context(env,part,base):
    owner=env.merge_modules.get('P4BO')
    with p4bj_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4bo_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4bo_elliptic_query']='80e436bcf98b5d4a9e87b3f39b332234e3b9dfd287652ad41743d8844cd67d0d'
PARTS+=('P4BO',)
MAP_CHANGES['P4BO']=set()
OTHER_CHANGES['P4BO']=set()


@contextmanager
def p4bp_query_context(env,part,base):
    owner=env.merge_modules.get('P4BP')
    with p4bo_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4bp_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4bp_elliptic_query']='ca49eabcb87b5c3355ba3e23cc4e554b713abf8e84d11ae43d247b664435ec70'
PARTS+=('P4BP',)
MAP_CHANGES['P4BP']=set()
OTHER_CHANGES['P4BP']=set()

PRO4_PINS['designp4bl_full_source_core']='5729dd309be73e2150b2f8b907c908bd9e283ae6dea1321d37ac3b59a6c9f098'
PRO4_PINS['designp4aa_retired_mux_primitives']='f4486a7ece4c4d606f2a065ef539b51449ddbf721f9555502778868ecce1c9b8'
PRO4_PINS['designp4bl_second_seed_full_source']='41d77a46edef838cd53b09004b1382cb13a599aebb5f73713f6adda769d71d3a'
PARTS+=('P4BL',)
MAP_CHANGES['P4BL']=set()
OTHER_CHANGES['P4BL']=set()

def p4bl_full_source_context(env):
    owner=env.merge_modules.get('P4BL')
    if owner is None:
        return nullcontext()
    return owner.install(env.full_source_core, env.full_source_mux, PRO4_PINS['designp4bl_second_seed_full_source'])

PRO4_PINS['designp4bm_fold_full_source']='5dfec6ea20d15df6994f354a22386fa4048f06a2c15711ace541373303200f0d'
PARTS+=('P4BM',)
MAP_CHANGES['P4BM']=set()
OTHER_CHANGES['P4BM']=set()

def p4bm_full_source_context(env):
    owner=env.merge_modules.get('P4BM')
    if owner is None:
        return nullcontext()
    return owner.install(env.full_source_core, env.full_source_mux, PRO4_PINS['designp4bm_fold_full_source'])

PRO4_PINS['designp4bn_first_seed_full_source']='bece48f2b681b59b07bf108f95ef72a68edd45eaced9a62f80b535941ea1512e'
PARTS+=('P4BN',)
MAP_CHANGES['P4BN']=set()
OTHER_CHANGES['P4BN']=set()

def p4bn_full_source_context(env):
    owner=env.merge_modules.get('P4BN')
    if owner is None:
        return nullcontext()
    return owner.install(env.full_source_core, env.full_source_mux, PRO4_PINS['designp4bn_first_seed_full_source'])


@contextmanager
def p4bq_query_context(env,part,base):
    owner=env.merge_modules.get('P4BQ')
    with p4bp_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4bq_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4bq_elliptic_query']='e26e2a300d592ce87fef93a9700c5d981092ca4ac655839e3193db3e3a5e54f2'
PARTS+=('P4BQ',)
MAP_CHANGES['P4BQ']=set()
OTHER_CHANGES['P4BQ']=set()


@contextmanager
def p4br_query_context(env,part,base):
    owner=env.merge_modules.get('P4BR')
    with p4bq_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4br_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4br_elliptic_query']='ae849b0954a76f0e51c97f58cdaa352d324fa3e5f25d1a34a85d2dd22521e9a7'
PARTS+=('P4BR',)
MAP_CHANGES['P4BR']=set()
OTHER_CHANGES['P4BR']=set()


@contextmanager
def p4bs_query_context(env,part,base):
    owner=env.merge_modules.get('P4BS')
    with p4br_query_context(env,part,base) as previous:
        if owner is None:
            yield (None,None,*previous)
            return
        partial=env.key.P
        original=partial.First.node_view
        paircode=partial.pair_query.__code__
        open_calls={}
        trace=dict(rows=[],restored=False)
        def observed(b,word,node):
            frame=sys._getframe(1)
            while frame and frame.f_code is not paircode:
                frame=frame.f_back
            if frame is None:
                return original(b,word,node)
            h=frame.f_locals['h']
            q=partial.F.invert(h) if h else None
            if q not in owner.TABLES:
                return original(b,word,node)
            ident=id(frame)
            initial=open_calls.pop(ident,None)
            raw=getattr(b,'T',None)
            live=b.num_allocated_qubits
            out=original(b,word,node)
            assert b.num_allocated_qubits==live and getattr(b,'T',None)==raw
            if initial is None:
                open_calls[ident]=(raw,live)
            else:
                start,entry=initial
                assert entry==live and (raw is None or raw-start==owner.RANKS[q])
                trace['rows'].append(dict(q=q,reverse=bool(frame.f_locals['reverse']),entry_live=entry,
                                          observed_raw=None if raw is None else raw-start))
            return out
        partial.First.node_view=observed
        try:
            with owner.install(env.key,PRO4_PINS['designp4bs_elliptic_query']) as binding:
                yield (trace,binding,*previous)
        finally:
            assert partial.First.node_view is observed and not open_calls
            partial.First.node_view=original
            trace['restored']=True

PRO4_PINS['designp4bs_elliptic_query']='0566e877252aa0e1e5044d3b4aea84a5e11a82516af6bff89e3b63c5508cfe2e'
PARTS+=('P4BS',)
MAP_CHANGES['P4BS']=set()
OTHER_CHANGES['P4BS']=set()

def configure(parts):
    parts = tuple(p for p in PARTS if p in parts)
    assert 'P4R' not in parts or not {'P4E','P4F','P4I'}.intersection(parts), 'These selectors install competing first-three return providers'
    assert 'P4S' not in parts or 'P4G' not in parts, 'These selectors replace the same endpoint scalar return'
    assert 'P4Q' not in parts or 'P4D' in parts, 'P4Q uses the P4D private padded closing'
    assert 'P4P' not in parts or 'P4B' in parts, 'P4P uses the P4B ordinary reciprocal closing'
    assert '61B' not in parts or '61A' in parts, '61B is installed by design61.install together with 61A'
    assert '66B' not in parts or '66A' in parts, '66B uses 66A\'s norm_mask12 owner'
    assert '68A' not in parts or '61A' in parts, '68A replaces 61A\'s seam closing'
    assert '68B' not in parts or '63A' in parts, '68B wraps 63A\'s window transpose handoff'
    assert 'P4J' not in parts or {'61A','62A','62B','62C','63A','65A','66A','66B','67A','67B'} <= set(parts), 'P4J is qualified on the full D67/D68 stack'
    assert 'P4K' not in parts or {'61A','62A','62B','62C','63A','65A','66A','66B','67A','67B'} <= set(parts), 'P4K is qualified on the full D67/D68 stack'
    assert not {'P4J','P4K'} <= set(parts), 'P4J and P4K are alternative scan cache schedules'
    assert 'P4L' not in parts or {'61A','62A','62B','62C','63A','65A','66A','66B','67A','67B'} <= set(parts), 'P4L is qualified on the full D67/D68 stack'
    assert not {'P4J','P4L'} <= set(parts), 'P4J and P4L are alternative scan cache schedules'
    assert not {'P4K','P4L'} <= set(parts), 'P4K and P4L are alternative scan cache schedules'
    assert not {'P4E', 'P4F'} <= set(parts), 'P4E and P4F are alternative first3 bank schedules'
    assert len({'P4E', 'P4F', 'P4I'} & set(parts)) <= 1, 'P4E, P4F and P4I are alternative first3 bank schedules'
    assert 'P4M' not in parts or {'61A','62A','62B','62C','63A','65A','66A','66B','67A','67B'} <= set(parts), 'P4M is qualified on the full D67/D68 stack'
    assert 'P4N' not in parts or not {'P4J','P4K','P4L','P4M'}.intersection(parts), 'one scan schedule per selection'
    assert 'P4O' not in parts or not {'P4J','P4K','P4L','P4M','P4N'}.intersection(parts), 'one scan schedule per selection'
    assert 'P4M' not in parts or not {'P4J','P4K','P4L'}.intersection(parts), 'P4M has its own exclusive scan schedule'
    assert sha(P2_BUILDER) == P2_BUILDER_SHA
    for name in ('design60_general_gap_converter_upgrade', 'design56_key_padding_window_upgrade'):
        assert sha(CARBON / f'{name}.py') == CARBON_PINS[name] == sha(
            ROOT / ('carbon_d60' if '60' in name else 'carbon_d56') / 'v12_seven_pivot_upgrade' / f'{name}.py'), name
    env = P2.configure()  # Pro 2's exact pinned V12+D42+D50+D53+D56+D60 install with all of its checks
    before = P2.function_objects(env)
    assert all(before[label] is env.d60_after[label] for label in before)
    others_before = {label: getattr(owner, name) for label, (owner, name) in other_sites(env).items()}
    windows_before = P2.window_state()
    metadata, modules = {}, {}
    if '61A' in parts:
        D61 = modules['61'] = load_carbon('design61_outer_finish_seam_upgrade')
        metadata['design61'] = D61.install(env.pipeline, env.key, include_key_d61b='61B' in parts)
    if any(p in parts for p in ('62A', '62B', '62C')):
        D62 = modules['62'] = load_carbon('design62_trace_puncture_fold_upgrade')
        import quotient_phase84_mask_guard as Q84G
        import two_endpoint_fold_lowspace as FoldLow
        import two_endpoint_fold_aligned_pad as FoldPad
        import reopen_late_pair_padding as Pad
        import reopen_padding_norm_phase as PadPhase
        replaced = []
        if '62A' in parts:  # exactly design62.install's 62A lines
            prev_pq12 = Q84G.phase_quotients12
            pq12_62a = D62.make_d62a_phase_quotients12(Q84G, prev_pq12)
            pq12_62a._d62_installed = True
            Q84G.phase_quotients12 = pq12_62a
            replaced.append('quotient_phase84_mask_guard.phase_quotients12')
        if '62B' in parts:  # exactly design62.install's 62B lines
            lf_62b, lc_62b, pf_62b, pc_62b = D62.make_d62b_merged_fold_pair(FoldLow, FoldPad)
            FoldLow.forward = lf_62b
            FoldLow.closing = lc_62b
            FoldPad.forward = pf_62b
            FoldPad.closing = pc_62b
            env.d62b_padfold_closing = pc_62b
            replaced += ['two_endpoint_fold_lowspace.forward', 'two_endpoint_fold_lowspace.closing',
                         'two_endpoint_fold_aligned_pad.forward', 'two_endpoint_fold_aligned_pad.closing']
        if '62C' in parts:  # exactly design62.install's 62C lines
            ArMod = env.key.P.Base.Synthesis.Arithmetic
            orig_pad_closing = env.key.Padding.closing
            env.key.Padding.closing = D62.make_d62c_padded_closing(Pad, PadPhase, ArMod, orig_pad_closing)
            replaced.append('key.Padding.closing')
        metadata['design62_selected'] = dict(parts=[p for p in parts if p.startswith('62')],
                                             replaced_v12_functions=replaced)
    if '63A' in parts:
        D63 = modules['63'] = load_carbon('design63_wth_retained_flags_upgrade')
        metadata['design63'] = D63.install(env.pipeline, env.key)
    if '65A' in parts:
        TC = sys.modules['transpose14_core']
        # 65A wraps whatever TC.frame is: here it must still be the D56E frame (D60, 61A-63A leave it alone).
        assert TC.frame is before['core_frame_D56E'] is env.d60_before['core_frame_D56E']
        D65 = modules['65'] = load_carbon(D65_MODULE)
        metadata['design65'] = D65.install(env.pipeline, env.key)
        closure = inspect.getclosurevars(TC.frame).nonlocals
        assert TC.frame.__module__ == D65_MODULE and TC.frame.__name__ == 'frame_d65'
        assert closure['fallback_frame'] is env.d60_before['core_frame_D56E']
        assert closure['TC_mod'] is TC and closure['STP_mod'] is sys.modules['scalar_tail_phase_three']
    if any(p in parts for p in ('66A', '66B')):
        D66 = modules['66'] = load_carbon(D66_MODULE)  # bound only at emission (runtime_binding), nothing here
        metadata['design66'] = dict(parts=[p for p in parts if p.startswith('66')], converter_only=False,
                                    replaced_functions=list(D66.REPLACED_FUNCTIONS_66A)
                                    + (list(D66.REPLACED_FUNCTIONS_66B) if '66B' in parts else []))
    if any(p in parts for p in ('67A', '67B')):
        TC = sys.modules['transpose14_core']
        STP = sys.modules['scalar_tail_phase_three']
        local_before, frame_before = TC.local, TC.frame
        # 67A wraps D60's local (D61-D65 leave it alone); 67B wraps the 65A frame (or the D56E frame without 65A).
        assert local_before is before['core_local_D56F']
        assert local_before.__module__ == 'design60_general_gap_converter_upgrade' and local_before.__name__ == 'local_d60'
        if '65A' in parts:
            assert frame_before.__module__ == D65_MODULE and frame_before.__name__ == 'frame_d65'
        else:
            assert frame_before is env.d60_before['core_frame_D56E']
        D67 = modules['67'] = load_carbon(D67_MODULE)
        metadata['design67'] = D67.install(env.pipeline, env.key, include_67a='67A' in parts,
                                           include_67b='67B' in parts)
        if '67A' in parts:
            closure = inspect.getclosurevars(TC.local).nonlocals
            assert TC.local.__module__ == D67_MODULE and TC.local.__name__ == 'local_d67a'
            assert closure['prev_local'] is local_before and closure['TC_mod'] is TC
        else:
            assert TC.local is local_before
        if '67B' in parts:
            closure = inspect.getclosurevars(TC.frame).nonlocals
            assert TC.frame.__module__ == D67_MODULE and TC.frame.__name__ == 'frame_d67b'
            assert closure['prev_frame'] is frame_before
            assert closure['general_fallback_frame'] is env.d60_before['core_frame_D56E']
            assert closure['TC_mod'] is TC and closure['STP_mod'] is STP
            assert closure['use_67a_in_tail'] is ('67A' in parts)
        else:
            assert TC.frame is frame_before
        env.d67_local_before, env.d67_frame_before = local_before, frame_before
    if 'P4AI' in parts and '67B' in parts:
        env.p4ai_original_cspb=modules['67']._cond_scale_phase_b
    if any(p in parts for p in ('68A', '68B')):
        configure_d68(env, parts, metadata, modules)
    if 'P4A' in parts:
        P4A = modules['P4A'] = load_pro4('designp4a_endpoint_width')
        metadata['pro4a_optional_width_support'] = dict(
            local_peak_Q=889, added_unconditional_T=42, whole_decoder_width_reduced=False,
            replaced_functions=list(P4A.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4a_endpoint_width'],
            scope='Restoring runtime context; no installed V12/Carbon function is replaced.',
        )

    if 'P4B' in parts:
        P4B = modules['P4B'] = load_pro4('designp4b_coupled_norm_inverse')
        metadata['pro4b_coupled_norm_inverse'] = dict(
            replaced_functions=list(P4B.REPLACED_FUNCTIONS),
            replaced_aliases=list(P4B.REPLACED_ALIASES),
            source_sha256=PRO4_PINS['designp4b_coupled_norm_inverse'],
            expected_key_calls=25, expected_finish_calls=16,
            raw_T_saved_per_ordinary_call=2,
            net_mean_T_saved_model=dict(label='[modelled]',value=41,
                scope='41 calls times measured isolated1T post-retention saving; full postpass pending'),
            scope='Restoring caller context; installed D42, D61, packet and converter owners unchanged.',
        )

    if 'P4C' in parts:
        P4C = modules['P4C'] = load_pro4('designp4c_padding_prefix_width')
        metadata['pro4c_padding_prefix_width'] = dict(
            replaced_functions=list(P4C.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4c_padding_prefix_width'],
            expected_slots=list(range(18,33,2)),
            raw_T_delta=0, component_prefix_peak_Q=889,
            whole_decoder_width_reduced=False,
            scope='Private synthesis dispatcher; mapped padding prefix/closing and all other owners unchanged.',
        )

    if 'P4D' in parts:
        P4D = modules['P4D'] = load_pro4('designp4d_early_padding_return')
        metadata['pro4d_early_padding_return'] = dict(
            replaced_functions=list(P4D.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4d_early_padding_return'],
            expected_slots=list(range(18,33,2)), expected_early_calls=1,
            raw_T_delta=-4, emitted_mean_T_delta=dict(label='[modelled]',value=-2),
            component_return_peak_Q=889, whole_decoder_width_reduced=False,
            scope='Private return dispatcher; mapped D56A/D62C and all other owners unchanged.',
        )

    if 'P4E' in parts:
        P4E = modules['P4E'] = load_pro4('designp4e_first3_bank_width')
        metadata['pro4e_first3_bank_width'] = dict(
            replaced_functions=list(P4E.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4e_first3_bank_width'],
            expected_prefix_calls=1, expected_closing_calls=1,
            first3_prefix_peak_Q=883, raw_T_delta=90,
            emitted_mean_T_premium=dict(label='[modelled]',value=90),
            whole_decoder_width_reduced=False,
            scope='First3-only restoring caller context; all packet/converter/Finish owners unchanged.',
        )

    if 'P4F' in parts:
        P4F = modules['P4F'] = load_pro4('designp4f_first3_bit_loan')
        metadata['pro4f_first3_bit_loan'] = dict(
            replaced_functions=list(P4F.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4f_first3_bit_loan'],
            expected_prefix_calls=1, expected_closing_calls=1,
            first3_prefix_peak_Q=888, raw_T_delta=36,
            emitted_mean_T_premium=dict(label='[modelled]',value=36),
            whole_decoder_width_reduced=False,
            scope='First3-only one-coordinate bank loan; alternative to P4E, all other owners unchanged.',
        )

    if 'P4G' in parts:
        P4G = modules['P4G'] = load_pro4('designp4g_scalar_return_width')
        metadata['pro4g_scalar_return_width'] = dict(
            replaced_functions=list(P4G.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4g_scalar_return_width'],
            expected_key_calls=1, expected_scalar_calls=2,
            scalar_return_helpers=23, scalar_return_entry_Q=866, scalar_return_peak_Q=889,
            raw_T_delta=20, emitted_mean_T_premium=dict(label='[modelled]', value=20),
            whole_decoder_width_reduced=False,
            scope='Private endpoint return caller only; all packet/converter/Finish owners unchanged.',
        )

    if 'P4H' in parts:
        P4H = modules['P4H'] = load_pro4('designp4h_clean_tail_prefix')
        metadata['pro4h_clean_tail_prefix'] = dict(
            replaced_functions=list(P4H.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4h_clean_tail_prefix'],
            expected_key_calls=1, prefix_packets=7, temporary_loans=70,
            early_packet_peak_Q=888, maximum_new_helpers=23,
            raw_T_delta=0, emitted_mean_T_delta=dict(label='[modelled]', value=0),
            whole_decoder_width_reduced=False,
            scope='Private extraction prefix caller; original packet bodies/closings and final tail owner unchanged.',
        )

    if 'P4I' in parts:
        P4I = modules['P4I'] = load_pro4('designp4i_first3_asymmetric_width')
        metadata['pro4i_first3_asymmetric_width'] = dict(
            replaced_functions=list(P4I.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4i_first3_asymmetric_width'],
            expected_prefix_calls=1, expected_closing_calls=1,
            first3_prefix_peak_Q=883, first3_pair_peak_Q=888,
            original_return_calls=5, narrow_return_calls=1,
            raw_T_delta=6, emitted_mean_T_premium=dict(label='[modelled]', value=6),
            whole_decoder_width_reduced=False,
            scope='First3-only asymmetric bank schedule; alternative toP4E/P4F, all other owners unchanged.',
        )

    if 'P4J' in parts:
        P4J = modules['P4J'] = load_pro4('designp4j_gold_scan_cache')
        metadata['pro4j_gold_scan_cache'] = dict(
            replaced_functions=list(P4J.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4j_gold_scan_cache'],
            expected_scan_calls=1, predictions_by_cache_budget={13:221,14:232,15:243},
            raw_T_delta_at_Q890=-243,
            emitted_mean_T_saving_at_Q890=dict(label='[modelled]', value=203.28057861328125,
                law='243 - 6*E[zero selected-gauge masks at points128..4095]',
                distribution='uniform residual labels; exact correlated three-family selector model'),
            whole_decoder_width_reduced=False,
            scope='Scan-only exact quadratic caches; original provider body and every guard retained.',
        )

    if 'P4K' in parts:
        P4K = modules['P4K'] = load_pro4('designp4k_global_gold_scan_cache')
        metadata['pro4k_global_gold_scan_cache'] = dict(
            replaced_functions=list(P4K.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4k_global_gold_scan_cache'],
            expected_scan_calls=1, predictions_by_cache_budget={13:226,14:241,15:256},
            raw_T_delta_at_Q890=-256,
            emitted_mean_T_saving_at_Q890=dict(label='[modelled]', value=215.72650146484375,
                law='256 - 6*E[zero selected-gauge masks at points72..4095]',
                distribution='uniform residual labels; exact correlated three-family selector model'),
            whole_decoder_width_reduced=False,
            scope='Scan-only global exact quadratic caches; original provider body and every guard retained.',
        )

    if 'P4L' in parts:
        P4L = modules['P4L'] = load_pro4('designp4l_rank10_gold_scan_cache')
        metadata['pro4l_rank10_gold_scan_cache'] = dict(
            replaced_functions=list(P4L.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4l_rank10_gold_scan_cache'],
            expected_scan_calls=1, predictions_by_cache_budget={13:226,14:241,15:256},
            raw_T_delta_at_Q890=-256,
            emitted_mean_T_saving_at_Q890=dict(label='[modelled]', value=222.438751220703125,
                law='256 - 5*E[zero selected-gauge masks at points72..4095]',
                distribution='uniform residual labels; unchanged exact correlated three-family selector model'),
            whole_decoder_width_reduced=False,
            scope='Scan-only rank10 quadratic caches; radical pair retains the original mask guard; provider body and every guard retained.',
        )

    if 'P4M' in parts:
        P4M = modules['P4M'] = load_pro4('designp4m_end_mask_scan_cache')
        metadata['pro4m_end_mask_scan_cache'] = dict(
            replaced_functions=list(P4M.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4m_end_mask_scan_cache'], expected_scan_calls=1,
            predictions_by_cache_budget={13:226,14:241,15:256}, raw_T_delta_at_Q890=-256,
            executed_gain_over_P4L='four per zero effective mask at a predicted endpoint',
            scope='Ending Gold caches in the scan only.')

    if 'P4N' in parts:
        P4N = modules['P4N'] = load_pro4('designp4n_skip_gold_recovery')
        metadata['pro4n_skip_gold_recovery'] = dict(
            replaced_functions=list(P4N.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4n_skip_gold_recovery'], expected_scan_calls=1,
            predictions_by_cache_budget={13:226,14:241,15:256}, raw_T_delta_at_Q890=1548,
            executed_gain_over_P4M='four per accepted omission recovered at a nonzero endpoint',
            scope='Skip a zero-mask Gold update and repay its HMR debt on the original evaluation.')

    if 'P4O' in parts:
        P4O = modules['P4O'] = load_pro4('designp4o_parallel_gold_ends')
        metadata['pro4o_parallel_gold_ends'] = dict(
            replaced_functions=list(P4O.REPLACED_FUNCTIONS),
            source_sha256=PRO4_PINS['designp4o_parallel_gold_ends'], expected_scan_calls=1,
            predictions_by_cache_budget={13:226,14:241,15:256}, raw_T_delta_at_Q890=1548,
            executed_gain_over_P4M='four per distinct repair endpoint with a zero start and nonzero end',
            scope='Skip a zero-mask Gold update and repay its HMR debt on the original evaluation.')

    if 'P4P' in parts:
        P4P=modules['P4P']=load_pro4('designp4p_inverse_graph_erasure')
        metadata['pro4p_inverse_graph_erasure']=dict(
            source_sha256=PRO4_PINS['designp4p_inverse_graph_erasure'],replaced_functions=list(P4P.REPLACED_FUNCTIONS),
            expected_key_calls=25,expected_finish_calls=16,
            mean_gain_model=41*7/16,scope='Three exact Clifford phases in each ordinary inner closing.')
    if 'P4Q' in parts:
        P4Q=modules['P4Q']=load_pro4('designp4q_padded_inverse_graph')
        metadata['pro4q_padded_inverse_graph']=dict(source_sha256=PRO4_PINS['designp4q_padded_inverse_graph'],
            replaced_functions=list(P4Q.REPLACED_FUNCTIONS),expected_padded_calls=8,model_increment=8*7/16)
    if 'P4R' in parts:
        P4R=modules['P4R']=load_pro4('designp4r_first3_child_phase')
        metadata['pro4r_first3_child_phase']=dict(source_sha256=PRO4_PINS['designp4r_first3_child_phase'],
            replaced_functions=list(P4R.REPLACED_FUNCTIONS),expected_actual_returns=6,mean_increment_model=6*7/16)
    if 'P4S' in parts:
        P4S=modules['P4S']=load_pro4('designp4s_endpoint_inverse_graph')
        metadata['pro4s_endpoint_inverse_graph']=dict(source_sha256=PRO4_PINS['designp4s_endpoint_inverse_graph'],
            replaced_functions=list(P4S.REPLACED_FUNCTIONS),expected_scalar_returns=2,
            mean_increment_model=54*(2**-9-2**-12))
    if 'P4T' in parts:
        P4T=modules['P4T']=load_pro4('designp4t_lifted_query')
        metadata['pro4t_lifted_query']=dict(source_sha256=PRO4_PINS['designp4t_lifted_query'],
            replaced_functions=list(P4T.REPLACED_FUNCTIONS),expected_queries=P4T.EXPECTED,raw_reduction=36)
    if 'P4U' in parts:
        P4U=modules['P4U']=load_pro4('designp4u_lifted_connections')
        metadata['pro4u_lifted_queries']=dict(source_sha256=PRO4_PINS['designp4u_lifted_connections'],
            replaced_functions=list(P4U.REPLACED_FUNCTIONS),expected_queries=P4U.EXPECTED,raw_reduction=180)
    if 'P4V' in parts:
        P4V=modules['P4V']=load_pro4('designp4v_last_seed_graph')
        metadata['pro4v_last_seed_graph']=dict(source_sha256=PRO4_PINS['designp4v_last_seed_graph'],
            replaced_functions=list(P4V.REPLACED_FUNCTIONS),expected_last_seed_returns=1,
            mean_increment_model=27*(2**-9-2**-12))
    if 'P4W' in parts:
        P4W=modules['P4W']=load_pro4('designp4w_elliptic_query')
        metadata['pro4w_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4w_elliptic_query'],
            replaced_functions=list(P4W.REPLACED_FUNCTIONS),expected_queries=P4W.EXPECTED,raw_reduction=12)
    if 'P4X' in parts:
        owner=modules['P4X']=load_pro4('designp4x_elliptic_query')
        metadata['p4x_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4x_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=6)
    if 'P4Y' in parts:
        owner=modules['P4Y']=load_pro4('designp4y_elliptic_query')
        metadata['p4y_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4y_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4Z' in parts:
        owner=modules['P4Z']=load_pro4('designp4z_elliptic_query')
        metadata['p4z_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4z_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AC' in parts:
        owner=modules['P4AC']=load_pro4('designp4ac_elliptic_query')
        metadata['p4ac_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4ac_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AD' in parts:
        owner=modules['P4AD']=load_pro4('designp4ad_prefix_flag_refit')
        metadata['pro4ad_prefix_flag_refit']=dict(source_sha256=PRO4_PINS['designp4ad_prefix_flag_refit'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),internal_slots=list(owner.SLOTS),raw_reduction=7,
            measured_phase_terms_per_handover=1,modeled_increment_after_MF8=3.5)
    if 'P4AE' in parts:
        owner=modules['P4AE']=load_pro4('designp4ae_endpoint_flag_refit')
        metadata['pro4ae_endpoint_flag_refit']=dict(source_sha256=PRO4_PINS['designp4ae_endpoint_flag_refit'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),terminal_slot=31,raw_reduction=1,modeled_increment_after_MF8=0.5)
    if 'P4AF' in parts:
        owner=modules['P4AF']=load_pro4('designp4af_elliptic_query')
        metadata['p4af_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4af_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AG' in parts:
        owner=modules['P4AG']=load_pro4('designp4ag_elliptic_query')
        metadata['p4ag_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4ag_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AH' in parts:
        owner=modules['P4AH']=load_pro4('designp4ah_elliptic_query')
        metadata['p4ah_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4ah_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AI' in parts:
        modules['P4AI']=load_pro4('designp4ai_pro2_banked')
        env.p4ai_sources=tuple(load_pro4(n) for n in ('designp4ai_conditional_scale_phase', 'designp4ai_masked_tensor_product'))
        metadata['pro4ai_pro2_banked']=dict(source_sha256=PRO4_PINS['designp4ai_pro2_banked'],
            component_sha256={n:PRO4_PINS[n] for n in ('designp4ai_conditional_scale_phase', 'designp4ai_masked_tensor_product')},
            replaced_functions=['design67._cond_scale_phase_b','design68.masked_mul_karatsuba64'])
    if 'P4AJ' in parts:
        owner=modules['P4AJ']=load_pro4('designp4aj_elliptic_query')
        metadata['p4aj_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4aj_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AK' in parts:
        owner=modules['P4AK']=load_pro4('designp4ak_elliptic_query')
        metadata['p4ak_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4ak_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4AL' in parts:
        owner=modules['P4AL']=load_pro4('designp4al_elliptic_query')
        metadata['p4al_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4al_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AM' in parts:
        owner=modules['P4AM']=load_pro4('designp4am_elliptic_query')
        metadata['p4am_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4am_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AP' in parts:
        owner=modules['P4AP']=load_pro4('designp4ap_elliptic_query')
        metadata['p4ap_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4ap_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AQ' in parts:
        owner=modules['P4AQ']=load_pro4('designp4aq_elliptic_query')
        metadata['p4aq_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4aq_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=36)
    if 'P4AR' in parts:
        owner=modules['P4AR']=load_pro4('designp4ar_elliptic_query')
        metadata['p4ar_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4ar_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=18)
    if 'P4AT' in parts:
        owner=modules['P4AT']=load_pro4('designp4at_elliptic_query')
        metadata['p4at_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4at_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4AV' in parts:
        owner=modules['P4AV']=load_pro4('designp4av_elliptic_query')
        metadata['p4av_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4av_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4AZ' in parts:
        owner=modules['P4AZ']=load_pro4('designp4az_elliptic_query')
        metadata['p4az_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4az_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BA' in parts:
        owner=modules['P4BA']=load_pro4('designp4ba_elliptic_query')
        metadata['p4ba_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4ba_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BB' in parts:
        owner=modules['P4BB']=load_pro4('designp4bb_elliptic_query')
        metadata['p4bb_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4bb_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BC' in parts:
        owner=modules['P4BC']=load_pro4('designp4bc_elliptic_query')
        metadata['p4bc_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4bc_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BE' in parts:
        owner=modules['P4BE']=load_pro4('designp4be_elliptic_query')
        metadata['p4be_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4be_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BH' in parts:
        owner=modules['P4BH']=load_pro4('designp4bh_elliptic_query')
        metadata['p4bh_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4bh_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BI' in parts:
        owner=modules['P4BI']=load_pro4('designp4bi_elliptic_query')
        metadata['p4bi_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4bi_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BJ' in parts:
        owner=modules['P4BJ']=load_pro4('designp4bj_elliptic_query')
        metadata['p4bj_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4bj_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BO' in parts:
        owner=modules['P4BO']=load_pro4('designp4bo_elliptic_query')
        metadata['p4bo_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4bo_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BP' in parts:
        owner=modules['P4BP']=load_pro4('designp4bp_elliptic_query')
        metadata['p4bp_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4bp_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BL' in parts:
        modules['P4BL']=load_pro4('designp4bl_second_seed_full_source')
        if not hasattr(env,'full_source_core'):
            env.full_source_core=load_pro4('designp4bl_full_source_core')
            env.full_source_mux=load_pro4('designp4aa_retired_mux_primitives')
        assert sha(env.full_source_core.__file__)==PRO4_PINS['designp4bl_full_source_core'] and sha(env.full_source_mux.__file__)==PRO4_PINS['designp4aa_retired_mux_primitives']
        metadata['p4bl_endpoint']=dict(source_sha256=PRO4_PINS['designp4bl_second_seed_full_source'],replaced_functions=list(modules['P4BL'].REPLACED_FUNCTIONS),scope='last_seed',ordinal=2,products=1)
    if 'P4BM' in parts:
        modules['P4BM']=load_pro4('designp4bm_fold_full_source')
        if not hasattr(env,'full_source_core'):
            env.full_source_core=load_pro4('designp4bl_full_source_core')
            env.full_source_mux=load_pro4('designp4aa_retired_mux_primitives')
        assert sha(env.full_source_core.__file__)==PRO4_PINS['designp4bl_full_source_core'] and sha(env.full_source_mux.__file__)==PRO4_PINS['designp4aa_retired_mux_primitives']
        metadata['p4bm_endpoint']=dict(source_sha256=PRO4_PINS['designp4bm_fold_full_source'],replaced_functions=list(modules['P4BM'].REPLACED_FUNCTIONS),scope='fold',ordinal=1,products=2)
    if 'P4BN' in parts:
        modules['P4BN']=load_pro4('designp4bn_first_seed_full_source')
        if not hasattr(env,'full_source_core'):
            env.full_source_core=load_pro4('designp4bl_full_source_core')
            env.full_source_mux=load_pro4('designp4aa_retired_mux_primitives')
        assert sha(env.full_source_core.__file__)==PRO4_PINS['designp4bl_full_source_core'] and sha(env.full_source_mux.__file__)==PRO4_PINS['designp4aa_retired_mux_primitives']
        metadata['p4bn_endpoint']=dict(source_sha256=PRO4_PINS['designp4bn_first_seed_full_source'],replaced_functions=list(modules['P4BN'].REPLACED_FUNCTIONS),scope='last_seed',ordinal=1,products=2)
    if 'P4BQ' in parts:
        owner=modules['P4BQ']=load_pro4('designp4bq_elliptic_query')
        metadata['p4bq_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4bq_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BR' in parts:
        owner=modules['P4BR']=load_pro4('designp4br_elliptic_query')
        metadata['p4br_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4br_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=12)
    if 'P4BS' in parts:
        owner=modules['P4BS']=load_pro4('designp4bs_elliptic_query')
        metadata['p4bs_elliptic_query']=dict(source_sha256=PRO4_PINS['designp4bs_elliptic_query'],
            replaced_functions=list(owner.REPLACED_FUNCTIONS),expected_queries=owner.EXPECTED,raw_reduction=6)
    after = P2.function_objects(env)
    changed = {label for label in before if before[label] is not after[label]}
    expected = set().union(*(MAP_CHANGES[p] for p in parts)) if parts else set()
    assert changed == expected, (sorted(changed), sorted(expected))
    for label in changed:
        assert after[label].__module__.startswith(('design62_', 'design63_', 'design65_', 'design67_', 'design68_')), (
            label, after[label].__module__)
    Hooks.alias_checks(after)
    assert after['core_scalar_slot'] is after['scalar_slot_alias']
    assert P2.window_state() == windows_before == env.d60_windows
    others_after = {label: getattr(owner, name) for label, (owner, name) in other_sites(env).items()}
    others_changed = {label for label in others_before if others_before[label] is not others_after[label]}
    others_expected = set().union(*(OTHER_CHANGES[p] for p in parts)) if parts else set()
    assert others_changed == others_expected, (sorted(others_changed), sorted(others_expected))
    env.merge_parts = parts
    env.merge_metadata = metadata
    env.merge_modules = modules
    env.merge_installed_map = {
        label: dict(changed_by_carbon=label in changed, before=Bank.function_record(before[label]),
                    after=Bank.function_record(after[label])) for label in before}
    env.merge_other_map = {
        label: dict(changed_by_carbon=label in others_changed, before=Bank.function_record(others_before[label]),
                    after=Bank.function_record(others_after[label])) for label in others_before}
    # Pro 2's verify_return and binding context use these: point them at the post-Carbon objects.
    env.d60_after = after
    env.d60_hook_map = Hooks.records(Hooks.objects(env, Bank), Bank)
    return env


def configure_d68(env, parts, metadata, modules):
    """Install design68 exactly as Carbon's merged_d68_builder.py does (install(env, 68A, 68B, q889 adaptivity on)),
    checking by object identity what each part replaces, then attach the 68W inertness recorders."""
    import finish_outer_seam as SeamMod
    import window_transpose_handoff as WTH
    import transpose14_window as TW
    import quotient_phase84_mask_guard as Q84G
    assert env.pipeline.P.Seam is SeamMod
    seam_before = SeamMod.outer_closing_with_inverse
    assert env.pipeline.P.Seam.outer_closing_with_inverse is seam_before
    assert seam_before.__module__ == 'design61_outer_finish_seam_upgrade', seam_before.__module__
    assert seam_before.__name__ == 'outer_closing_with_inverse_d61a', seam_before.__name__
    map_before = P2.function_objects(env)
    wth_before = WTH.emit
    assert TW.transpose_tensor is WTH
    assert wth_before is map_before['transpose_window_D56B'] is map_before['transpose_alias_D56B']
    assert wth_before.__module__ == 'design63_wth_retained_flags_upgrade' and wth_before.__name__ == 'emit_d63_wth'
    pq12_before = Q84G.phase_quotients12
    if '62A' in parts:
        assert pq12_before.__module__ == 'design62_trace_puncture_fold_upgrade', pq12_before.__module__
    D67 = modules.get('67')
    cspb_before = D67._cond_scale_phase_b if D67 is not None else None
    if D67 is not None:
        assert cspb_before.__module__ == D67_MODULE and cspb_before.__name__ == '_cond_scale_phase_b'
    env.merge_parts = parts  # design68.install reads these (Carbon sets them before the install too)
    env.merge_modules = modules
    D68 = modules['68'] = load_carbon(D68_MODULE)
    metadata['design68'] = D68.install(env, include_68a='68A' in parts, include_68b='68B' in parts,
                                       enable_q889_adaptivity=True)
    if '68A' in parts:
        new = SeamMod.outer_closing_with_inverse
        assert new is not seam_before and env.pipeline.P.Seam.outer_closing_with_inverse is new
        assert new.__module__ == D68_MODULE and new.__name__ == 'outer_closing_with_inverse_d68a'
        assert inspect.getclosurevars(new).nonlocals['SeamMod'] is SeamMod
    else:
        assert SeamMod.outer_closing_with_inverse is seam_before
    if '68B' in parts:
        new = WTH.emit
        closure = inspect.getclosurevars(new).nonlocals
        assert new.__module__ == D68_MODULE and new.__name__ == 'emit_d68b_wth'
        assert closure['prev_d63_wth'] is wth_before and closure['D63_mod'] is modules['63']
        assert closure['FIELD'] is WTH.FIELD and closure['ThirdFlagHandoff'] is WTH.ThirdFlagHandoff
        assert TW.transpose_tensor is WTH
    else:
        assert WTH.emit is wth_before
    if '62A' in parts:
        new = Q84G.phase_quotients12
        closure = inspect.getclosurevars(new).nonlocals
        assert new.__module__ == D68_MODULE and new.__name__ == 'phase_quotients12_d68w'
        assert closure['prev_pq12_62a'] is pq12_before
        assert closure['fallback_pq12'] is inspect.getclosurevars(pq12_before).nonlocals['fallback_pq12']
    else:
        assert Q84G.phase_quotients12 is pq12_before
    if D67 is not None:
        new = D67._cond_scale_phase_b
        assert new.__module__ == D68_MODULE and new.__name__ == '_cond_scale_phase_b_68w'
        assert inspect.getclosurevars(new).nonlocals['orig_cspb'] is cspb_before
    env.d68_before = dict(seam=seam_before, wth=wth_before, pq12=pq12_before, cspb=cspb_before)


def d68_recorders(env, rec):
    """Wrap design68's module globals (looked up at call time; not Pro 2 map entries) and D67._cond_scale_phase_b
    with call recorders. Returns a restore function that also checks the originals are back."""
    D68 = env.merge_modules['68']
    D67 = env.merge_modules.get('67')
    saved = []
    rec.update(get_max_q=Counter(), can_hold=Counter(), masked_mul_max_helpers=Counter(), cspb_max_helpers=Counter())

    def wrap(owner, name, make):
        original = getattr(owner, name)
        setattr(owner, name, make(original))
        saved.append((owner, name, original))

    wrap(D68, '_get_max_q', lambda f: (lambda builder, default=890: (
        lambda v: (rec['get_max_q'].update([v]), v)[1])(f(builder, default))))
    wrap(D68, '_can_hold', lambda f: (lambda builder, extra_q, default_max=890: (
        lambda v: (rec['can_hold'].update([f'{extra_q}:{v}']), v)[1])(f(builder, extra_q, default_max))))

    def mm(f):
        def masked_mul_recorded(builder, middle_wire, q1, y2, h2, *, max_helpers=11):
            rec['masked_mul_max_helpers'].update([max_helpers])
            return f(builder, middle_wire, q1, y2, h2, max_helpers=max_helpers)
        return masked_mul_recorded
    wrap(D68, 'masked_mul_karatsuba64', mm)
    if D67 is not None:
        def cs(f):
            def cspb_recorded(builder, words, masks, mult_on_1, inv_on_1, ctrl_wire, max_helpers=12):
                rec['cspb_max_helpers'].update([max_helpers])
                return f(builder, words, masks, mult_on_1, inv_on_1, ctrl_wire, max_helpers=max_helpers)
            return cspb_recorded
        wrap(D67, '_cond_scale_phase_b', cs)

    def restore():
        for owner, name, original in reversed(saved):
            setattr(owner, name, original)
        assert all(getattr(owner, name) is original for owner, name, original in saved)
        rec['recorders_restored'] = True
    return restore


def d68_checks(env, rec, d66_events):
    """68W inert at Q = 890 and 68B on its 11-helper path (see module docstring)."""
    out = {k: dict(v) if isinstance(v, Counter) else v for k, v in rec.items()}
    print(json.dumps(dict(d68_recorders=out)), flush=True)
    assert rec.get('recorders_restored') is True
    assert set(rec['get_max_q']) <= {890}, rec['get_max_q']
    assert all(key.endswith(':True') for key in rec['can_hold']), rec['can_hold']
    assert set(rec['cspb_max_helpers']) <= {11, 12}, rec['cspb_max_helpers']
    if '66A' in env.merge_parts:
        assert rec['can_hold']['25:True'] == 15, rec['can_hold']
        assert not any(row.get('mode') == '68W_24helper' for row in d66_events['affine_66a_calls'])
    if '68B' in env.merge_parts:
        assert rec['masked_mul_max_helpers'] == Counter({11: 12}), rec['masked_mul_max_helpers']
    out['D68W_inert_at_Q890_and_68B_11_helper_path'] = True
    return out


def probe(env, counts):
    """Census only: count calls (and entry live qubits) of the non-map Carbon sites; returns a restore function."""
    saved = []
    sites = other_sites(env)
    if '65' in env.merge_modules:  # design65 module-level helpers (looked up at call time; not Pro 2 map entries)
        D65 = env.merge_modules['65']
        sites.update(d65_frame_entries_all_n=(D65, '_is_d65_disabled'),  # once per TC.frame call, any n
                     d65_cond_scale_words=(D65, '_cond_scale_words'))  # 3 per fused n=2..1 frame call
    if '67' in env.merge_modules:
        D67 = env.merge_modules['67']
        sites.update(d67_entries_frame_and_local=(D67, '_is_d67_disabled'),  # once per frame_d67b / local_d67a call
                     d67_multiply_closing_18=(D67, 'multiply_closing_18'),  # 67A 18-helper closings
                     d67_cond_scale_phase_a=(D67, '_cond_scale_phase_a'),
                     d67_cond_scale_phase_b=(D67, '_cond_scale_phase_b'),
                     paired_scale_multiply_closing=(sys.modules['transpose14_core'].paired_scale, 'multiply_closing'))
    if '63' in env.merge_modules:
        sites.update(d63_disabled_queries=(env.merge_modules['63'], '_is_d63_disabled'))  # once per D63/D68 WTH or window call
    for label, (owner, name) in sites.items():
        original = getattr(owner, name)

        def wrapped(builder, *args, _label=label, _original=original, **kwargs):
            row = counts.setdefault(_label, dict(calls=0, entry_Q={}))
            row['calls'] += 1
            q = str(getattr(builder, 'num_allocated_qubits', None))
            row['entry_Q'][q] = row['entry_Q'].get(q, 0) + 1
            return _original(builder, *args, **kwargs)

        setattr(owner, name, wrapped)
        saved.append((owner, name, original))

    def restore():
        for owner, name, original in saved:
            setattr(owner, name, original)
    return restore


def merged_return_checks(env):
    if '67B' in env.merge_parts:
        # Same swap as for 65A, one level up: core_frame_D56E must be design67's frame wrapping the frame it replaced,
        # with the D56E frame as its general fallback; every other Pro 2 check unchanged; single record = design67's.
        frame = env.d60_after['core_frame_D56E']
        closure = inspect.getclosurevars(frame).nonlocals
        assert frame.__module__ == D67_MODULE and frame.__name__ == 'frame_d67b'
        assert closure['prev_frame'] is env.d67_frame_before
        assert closure['general_fallback_frame'] is env.d60_before['core_frame_D56E']
        if '65A' in env.merge_parts:
            inner = inspect.getclosurevars(env.d67_frame_before).nonlocals
            assert env.d67_frame_before.__module__ == D65_MODULE
            assert inner['fallback_frame'] is env.d60_before['core_frame_D56E']
        saved = env.d60_before
        env.d60_before = dict(saved, core_frame_D56E=frame)
        try:
            checks = P2.verify_return(env)
        finally:
            env.d60_before = saved
        rows = checks['scalar_calls']
        assert len(rows) == 1 and rows[0].get('mode') == D67_SCALAR_MODE, rows
        checks['D67_core_frame_is_design67_wrapping_previous_with_D56E_fallback'] = True
        checks['D67_single_scalar_slot_record_mode'] = rows[0]['mode']
    elif '65A' in env.merge_parts:
        # Pro 2's verify_return pins core_frame_D56E to the pre-D60 D56E frame. 65A replaces that entry on purpose,
        # so check the stricter pair instead (design65's frame + its fallback is that D56E frame), run every other
        # Pro 2 check unchanged, and require the single scalar-slot record to be design65's own.
        frame = env.d60_after['core_frame_D56E']
        assert frame.__module__ == D65_MODULE and frame.__name__ == 'frame_d65'
        assert inspect.getclosurevars(frame).nonlocals['fallback_frame'] is env.d60_before['core_frame_D56E']
        saved = env.d60_before
        env.d60_before = dict(saved, core_frame_D56E=frame)
        try:
            checks = P2.verify_return(env)
        finally:
            env.d60_before = saved
        rows = checks['scalar_calls']
        assert len(rows) == 1 and rows[0].get('mode') == D65_SCALAR_MODE, rows
        checks['D65_core_frame_is_design65_with_D56E_fallback'] = True
        checks['D65_single_scalar_slot_record_mode'] = rows[0]['mode']
    else:
        checks = P2.verify_return(env)
    if hasattr(env, 'd62b_padfold_closing'):
        pending = inspect.getclosurevars(env.d62b_padfold_closing).nonlocals['pending_fwd_zmasks']
        assert not pending
        checks['D62B_fold_pending_masks'] = 0
    if '67A' in env.merge_parts:
        local = env.d60_after['core_local_D56F']
        assert local.__module__ == D67_MODULE and local.__name__ == 'local_d67a'
        assert inspect.getclosurevars(local).nonlocals['prev_local'] is env.d67_local_before
        checks['D67A_core_local_is_design67_wrapping_D60_local'] = True
    return checks


def d66_binding(env, events):
    """Enter design66's runtime binding inside Pro 2's affine context, checking what it replaces and restores."""
    from contextlib import contextmanager

    @contextmanager
    def ctx():
        D66 = env.merge_modules['66']
        owner, name = Hooks.sites(env, Bank)[Hooks.AFFINE_ENTRY]
        assert owner is env.key.P.Seam.Div.A
        pro2_owner = getattr(owner, name)  # Pro 2's active affine135 owner (installed by Affine.binding)
        assert pro2_owner is Hooks.objects(env, Bank)[Hooks.AFFINE_ENTRY]
        changed_mod = sys.modules.get('owned_submitted_reciprocal_extraction2068')
        assert changed_mod is not None or '66B' not in env.merge_parts
        lp, lc = (changed_mod.late_prefix, changed_mod.late_closing) if changed_mod is not None else (None, None)
        D68 = env.merge_modules.get('68')
        binding = D68.runtime_binding_66_with_68w if D68 is not None else D66.runtime_binding  # as Carbon's builder
        with binding(env, '66A' in env.merge_parts, '66B' in env.merge_parts, events):
            active = getattr(owner, name)
            assert active is not pro2_owner
            if D68 is not None:  # 68W wrapper around a fresh 66A owner on the same ArMod
                assert active.__module__ == D68_MODULE and active.__name__ == 'phase_affine_quotient_68w', active
                closure = inspect.getclosurevars(active).nonlocals
                inner = closure['d66a_fn']
                assert inner.__module__ == D66_MODULE and inner.__name__ == 'phase_affine_quotient_66a', inner
                assert closure['ArMod'] is owner
            else:
                assert active.__module__ == D66_MODULE, active
                assert active.__name__ == 'phase_affine_quotient_66a'
            if '66B' in env.merge_parts:
                assert changed_mod.late_prefix.__name__ == 'late_prefix_66b'
                assert changed_mod.late_closing.__name__ == 'late_closing_66b'
            elif changed_mod is not None:
                assert changed_mod.late_prefix is lp and changed_mod.late_closing is lc
            yield events
        assert getattr(owner, name) is pro2_owner
        if changed_mod is not None:
            assert changed_mod.late_prefix is lp and changed_mod.late_closing is lc
        events['restored_pro2_affine_owner_and_extraction2068'] = True
    return ctx()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--parts', default='', help='comma list from ' + ','.join(PARTS) + ' (empty = Pro 2 only)')
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--census', action='store_true')
    parser.add_argument('--probe', action='store_true', help='census only: count calls of the non-map Carbon sites')
    parser.add_argument('--check-only', action='store_true', help='configure and install only, no emission')
    parser.add_argument('--expected-raw-T', type=int)
    args = parser.parse_args()
    assert not args.receipt.exists()
    parts = [p for p in args.parts.split(',') if p]
    assert all(p in PARTS for p in parts), parts
    began = time.monotonic()
    if not (args.census or args.check_only):
        assert args.out is not None and args.out.name.endswith('.kmb.gz') and not args.out.exists()
    assert not args.probe or args.census
    env = configure(parts)
    common = dict(
        notice=NOTICE, source_sha256=sha(__file__), parts=list(env.merge_parts),
        pro2_builder_sha256=P2_BUILDER_SHA, pro2_pins=P2.PINS, carbon_pins=CARBON_PINS,
        runtime_bindings=env.baseline['imported_runtime_bindings'],
        pro2_D60_installed_function_map=env.d60_installed_map,
        merge_installed_function_map=env.merge_installed_map, merge_other_function_map=env.merge_other_map,
        carbon_install_metadata=env.merge_metadata, actual_windows=env.d60_windows,
        python=sys.version, official_kickmix_file=None)
    import kickmix
    common['official_kickmix_file'] = str(Path(kickmix.__file__).resolve())
    common['official_kickmix_sha256'] = sha(kickmix.__file__)
    if args.check_only:
        report = dict(common, status='PASS_MERGED_CONFIGURE_AND_INSTALL_CHECK_ONLY', seconds=time.monotonic()-began)
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps(dict(status=report['status'], parts=report['parts'], seconds=report['seconds'])), flush=True)
        return
    if args.census:
        Bank.Prior.fast_counter(env)
        builder = env.Count(P2.EXPECTED_Q)
    else:
        builder = env.km.CircuitBuilder()
        builder.set_max_qubits(P2.EXPECTED_Q)
    words = [builder.create_quantum_register(12, f'S{j}') for j in range(70)]
    masks = [builder.create_classical_register(12, f'E{j}') for j in range(4095)]
    stages, packet_events, affine_events, probe_counts, d66_events = [], {}, [], {}, {}

    def stage(label):
        if args.census:
            builder.stage(label)
        if isinstance(label, str):
            row = dict(stage=label, live_Q=builder.num_allocated_qubits, seconds=time.monotonic()-began)
            if args.census:
                row['T'] = builder.T
            stages.append(row)
            print(json.dumps(row), flush=True)

    def p4ai_emit():
        pro4_events = {}
        restore = probe(env, probe_counts) if args.probe else (lambda: None)
        d68_rec = {}
        restore68 = d68_recorders(env, d68_rec) if '68' in env.merge_modules else (lambda: None)
        try:
            with Hooks.cumulative_extensions(env, Bank, Affine, env.d60_hook_map,
                                             packet_events, affine_events) as binding_trace:
                with (d66_binding(env, d66_events) if '66' in env.merge_modules else contextlib.nullcontext()):
                    ctx_p4a = (env.merge_modules['P4A'].install(
                        env.pipeline, env.key, expected_calls=1,
                        expected_source_sha256=PRO4_PINS['designp4a_endpoint_width'])
                        if 'P4A' in env.merge_modules else nullcontext())
                    with ctx_p4a as p4a_binding:
                        ctx_p4b = (env.merge_modules['P4B'].install(
                            env.pipeline, env.key,
                            PRO4_PINS['designp4b_coupled_norm_inverse'],
                            expected_key_calls=25, expected_finish_calls=16)
                            if 'P4B' in env.merge_modules else nullcontext())
                        ctx_p4p=(env.merge_modules['P4P'].install(env.merge_modules['P4B'],PRO4_PINS['designp4p_inverse_graph_erasure'])
                                 if 'P4P' in env.merge_modules else nullcontext())
                        with p4bs_query_context(env,ctx_p4p,ctx_p4b) as (p4bs_trace,p4bs_binding,p4br_trace,p4br_binding,p4bq_trace,p4bq_binding,p4bp_trace,p4bp_binding,p4bo_trace,p4bo_binding,p4bj_trace,p4bj_binding,p4bi_trace,p4bi_binding,p4bh_trace,p4bh_binding,p4be_trace,p4be_binding,p4bc_trace,p4bc_binding,p4bb_trace,p4bb_binding,p4ba_trace,p4ba_binding,p4az_trace,p4az_binding,p4av_trace,p4av_binding,p4at_trace,p4at_binding,p4ar_trace,p4ar_binding,p4aq_trace,p4aq_binding,p4ap_trace,p4ap_binding,p4am_trace,p4am_binding,p4al_trace,p4al_binding,p4ak_trace,p4ak_binding,p4aj_trace,p4aj_binding,p4ah_trace,p4ah_binding,p4ag_trace,p4ag_binding,p4af_trace,p4af_binding,p4ae_trace,p4ae_binding,p4ad_trace,p4ad_binding,p4ac_trace,p4ac_binding,p4z_trace,p4z_binding,p4y_trace,p4y_binding,p4x_trace,p4x_binding,p4w_trace,p4w_binding,p4v_trace,p4v_binding,p4u_trace,p4u_binding,p4t_trace,p4t_binding,p4s_trace,p4s_binding,p4r_trace,p4r_binding,p4q_trace,p4q_binding,p4p_trace,p4p_binding,p4b_binding):
                            ctx_p4c = (env.merge_modules['P4C'].install(
                                env.pipeline, env.key,
                                PRO4_PINS['designp4c_padding_prefix_width'], expected_calls=8)
                                if 'P4C' in env.merge_modules else nullcontext())
                            with ctx_p4c as p4c_binding:
                                ctx_p4d = (env.merge_modules['P4D'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4d_early_padding_return'],
                                    expected_calls=8, expected_early_calls=1)
                                    if 'P4D' in env.merge_modules else nullcontext())
                                ctx_p4e = (env.merge_modules['P4E'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4e_first3_bank_width'],
                                    expected_prefix_calls=1, expected_closing_calls=1)
                                    if 'P4E' in env.merge_modules else nullcontext())
                                ctx_p4f = (env.merge_modules['P4F'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4f_first3_bit_loan'],
                                    expected_prefix_calls=1, expected_closing_calls=1)
                                    if 'P4F' in env.merge_modules else nullcontext())
                                ctx_p4i = (env.merge_modules['P4I'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4i_first3_asymmetric_width'],
                                    expected_prefix_calls=1, expected_closing_calls=1)
                                    if 'P4I' in env.merge_modules else nullcontext())
                                ctx_p4g = (env.merge_modules['P4G'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4g_scalar_return_width'],
                                    expected_key_calls=1, expected_scalar_calls=2)
                                    if 'P4G' in env.merge_modules else nullcontext())
                                ctx_p4h = (env.merge_modules['P4H'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4h_clean_tail_prefix'], expected_key_calls=1)
                                    if 'P4H' in env.merge_modules else nullcontext())
                                ctx_p4j = (env.merge_modules['P4J'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4j_gold_scan_cache'], expected_calls=1)
                                    if 'P4J' in env.merge_modules else nullcontext())
                                ctx_p4k = (env.merge_modules['P4K'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4k_global_gold_scan_cache'], expected_calls=1)
                                    if 'P4K' in env.merge_modules else nullcontext())
                                ctx_p4l = (env.merge_modules['P4L'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4l_rank10_gold_scan_cache'], expected_calls=1)
                                    if 'P4L' in env.merge_modules else nullcontext())
                                ctx_p4m = (env.merge_modules['P4M'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4m_end_mask_scan_cache'], expected_calls=1)
                                    if 'P4M' in env.merge_modules else nullcontext())
                                ctx_p4n = (env.merge_modules['P4N'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4n_skip_gold_recovery'], expected_calls=1)
                                    if 'P4N' in env.merge_modules else nullcontext())
                                ctx_p4o = (env.merge_modules['P4O'].install(
                                    env.pipeline, env.key,
                                    PRO4_PINS['designp4o_parallel_gold_ends'], expected_calls=1)
                                    if 'P4O' in env.merge_modules else nullcontext())
                                with ctx_p4d as p4d_binding, ctx_p4e as p4e_binding, ctx_p4f as p4f_binding, ctx_p4i as p4i_binding, ctx_p4g as p4g_binding, ctx_p4h as p4h_binding, ctx_p4j as p4j_binding, ctx_p4k as p4k_binding, ctx_p4l as p4l_binding, ctx_p4m as p4m_binding, ctx_p4n as p4n_binding, ctx_p4o as p4o_binding:
                                    with p4m_owner_trace(env) as p4m_trace, p4n_owner_trace(env) as p4n_trace, p4o_owner_trace(env) as p4o_trace:
                                        contract = env.Full.Full.emit(builder, words, masks, env.pipeline, env.key, stage)
                                    assert builder.num_allocated_qubits == 840
                                if p4l_binding is not None:
                                    assert p4l_binding['status'] == 'PASS_P4L_EXACT_GLOBAL_GOLD_RELATIONS_AND_ORIGINAL_SCAN_OWNERS_RESTORED'
                                    assert len(p4l_binding['calls']) == 1
                                    assert p4l_binding['embedded_relations_checked'] == 256
                                    assert p4l_binding['moments_per_relation'] == 106
                                    pro4_events['P4L'] = p4l_binding
                                if p4m_binding is not None:
                                    assert p4m_binding['status'] == 'PASS_P4M_EXACT_TARGET_MASK_ERASURE_AND_SCAN_OWNERS_RESTORED'
                                    assert len(p4m_binding['calls']) == 1
                                    assert p4m_binding['embedded_relations_checked'] == 256
                                    assert p4m_binding['moments_per_relation'] == 106
                                    p4m_binding['independent_builder_crossings'] = dict(p4m_trace)
                                    pro4_events['P4M'] = p4m_binding
                                    assert p4m_binding['calls'][0]['mask_guarded_prediction_points'] == 256
                                if p4n_binding is not None:
                                    assert p4n_binding['status'] == 'PASS_P4N_EXACT_OMISSION_RECOVERY_AND_SCAN_OWNERS_RESTORED'
                                    assert len(p4n_binding['calls']) == 1
                                    assert p4n_binding['embedded_relations_checked'] == 256
                                    assert p4n_binding['moments_per_relation'] == 106
                                    p4n_binding['independent_builder_crossings'] = dict(p4n_trace)
                                    pro4_events['P4N'] = p4n_binding
                                    assert p4n_binding['calls'][0]['mask_guarded_prediction_points'] == 256
                                    assert p4n_binding['calls'][0]['possible_recovery_ends'] == 164 and p4n_trace['extra_recovery_cells'] == 164
                                if p4o_binding is not None:
                                    assert p4o_binding['status'] == 'PASS_P4O_EXACT_BUCKET_RECOVERY_AND_SCAN_OWNERS_RESTORED'
                                    assert len(p4o_binding['calls']) == 1
                                    assert p4o_binding['embedded_relations_checked'] == 256
                                    assert p4o_binding['moments_per_relation'] == 106
                                    p4o_binding['independent_builder_crossings'] = dict(p4o_trace)
                                    pro4_events['P4O'] = p4o_binding
                                    assert p4o_binding['calls'][0]['mask_guarded_prediction_points'] == 256
                                    assert p4o_binding['calls'][0]['possible_recovery_ends'] == 164 and p4o_trace['extra_recovery_cells'] == 164
                                if p4k_binding is not None:
                                    assert p4k_binding['status'] == 'PASS_P4K_EXACT_GLOBAL_GOLD_RELATIONS_AND_ORIGINAL_SCAN_OWNERS_RESTORED'
                                    assert len(p4k_binding['calls']) == 1
                                    assert p4k_binding['embedded_relations_checked'] == 256
                                    assert p4k_binding['moments_per_relation'] == 106
                                    pro4_events['P4K'] = p4k_binding
                                if p4j_binding is not None:
                                    assert p4j_binding['status'] == 'PASS_P4J_EXACT_GOLD_RELATIONS_AND_ORIGINAL_SCAN_OWNERS_RESTORED'
                                    assert len(p4j_binding['calls']) == 1
                                    assert p4j_binding['embedded_relations_checked'] == 243
                                    assert p4j_binding['moments_per_relation'] == 106
                                    pro4_events['P4J'] = p4j_binding
                                if p4i_binding is not None:
                                    assert p4i_binding['status'] == 'PASS_P4I_FIRST3_SCOPES_DEBTS_AND_ORIGINAL_PROVIDERS_RESTORED'
                                    assert p4i_binding['prefix_inverse_calls'] == p4i_binding['return_inverse_calls'] == 6
                                    assert p4i_binding['original_return_calls'] == 5 and p4i_binding['narrow_return_calls'] == 1
                                    assert p4i_binding['pending_component_only_inverse_records'] == 0
                                    pro4_events['P4I'] = p4i_binding
                                if p4h_binding is not None:
                                    assert p4h_binding['status'] == 'PASS_P4H_SEVEN_PREFIX_SCOPES_AND_ALL_ORIGINAL_OWNERS_RESTORED'
                                    assert len(p4h_binding['invocations']) == 1 and p4h_binding['loan_count'] == 70
                                    pro4_events['P4H'] = p4h_binding
                                if p4g_binding is not None:
                                    assert p4g_binding['status'] == 'PASS_P4G_ENDPOINT_SCALAR_SCOPES_AND_ORIGINAL_OWNERS_RESTORED'
                                    assert len(p4g_binding['invocations']) == 1 and len(p4g_binding['calls']) == 2
                                    assert all(row['entry_Q'] == row['exit_Q'] == 866 for row in p4g_binding['calls'])
                                    pro4_events['P4G'] = p4g_binding
                                if p4f_binding is not None:
                                    assert p4f_binding['status'] == 'PASS_P4F_FIRST3_SCOPES_DEBTS_AND_ORIGINAL_PROVIDERS_RESTORED'
                                    assert p4f_binding['prefix_inverse_calls'] == p4f_binding['return_inverse_calls'] == 6
                                    assert p4f_binding['pending_component_only_inverse_records'] == 0
                                    pro4_events['P4F'] = p4f_binding
                                if p4e_binding is not None:
                                    assert p4e_binding['status'] == 'PASS_P4E_FIRST3_SCOPES_DEBTS_AND_ORIGINAL_PROVIDERS_RESTORED'
                                    assert p4e_binding['prefix_inverse_calls'] == p4e_binding['return_inverse_calls'] == 6
                                    assert p4e_binding['pending_component_only_inverse_records'] == 0
                                    pro4_events['P4E'] = p4e_binding
                                if p4d_binding is not None:
                                    assert p4d_binding['status'] == 'PASS_P4D_EXACT_RETURN_LIFETIMES_AND_ORIGINAL_OWNERS_RESTORED'
                                    assert sorted(row['slot'] for row in p4d_binding['calls']) == list(range(18,33,2))
                                    assert len(p4d_binding['early_calls']) == 1
                                    pro4_events['P4D'] = p4d_binding
                            if p4c_binding is not None:
                                assert p4c_binding['status'] == 'PASS_P4C_EXACT_PREFIX_SCOPES_AND_PROTECTED_OWNERS_RESTORED'
                                assert sorted(row['slot'] for row in p4c_binding['calls']) == list(range(18,33,2))
                                pro4_events['P4C'] = p4c_binding
                        if p4bs_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BS']
                            actual=p4bs_binding
                            rows=p4bs_trace['rows']
                            assert actual['status']=='PASS_P4BS_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4bs_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BS']=dict(**actual,outer_observation=p4bs_trace)
                        if p4br_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BR']
                            actual=p4br_binding
                            rows=p4br_trace['rows']
                            assert actual['status']=='PASS_P4BR_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4br_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BR']=dict(**actual,outer_observation=p4br_trace)
                        if p4bq_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BQ']
                            actual=p4bq_binding
                            rows=p4bq_trace['rows']
                            assert actual['status']=='PASS_P4BQ_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4bq_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BQ']=dict(**actual,outer_observation=p4bq_trace)
                        if p4bp_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BP']
                            actual=p4bp_binding
                            rows=p4bp_trace['rows']
                            assert actual['status']=='PASS_P4BP_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4bp_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BP']=dict(**actual,outer_observation=p4bp_trace)
                        if p4bo_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BO']
                            actual=p4bo_binding
                            rows=p4bo_trace['rows']
                            assert actual['status']=='PASS_P4BO_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4bo_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BO']=dict(**actual,outer_observation=p4bo_trace)
                        if p4bj_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BJ']
                            actual=p4bj_binding
                            rows=p4bj_trace['rows']
                            assert actual['status']=='PASS_P4BJ_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4bj_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BJ']=dict(**actual,outer_observation=p4bj_trace)
                        if p4bi_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BI']
                            actual=p4bi_binding
                            rows=p4bi_trace['rows']
                            assert actual['status']=='PASS_P4BI_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4bi_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BI']=dict(**actual,outer_observation=p4bi_trace)
                        if p4bh_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BH']
                            actual=p4bh_binding
                            rows=p4bh_trace['rows']
                            assert actual['status']=='PASS_P4BH_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4bh_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BH']=dict(**actual,outer_observation=p4bh_trace)
                        if p4be_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BE']
                            actual=p4be_binding
                            rows=p4be_trace['rows']
                            assert actual['status']=='PASS_P4BE_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4be_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BE']=dict(**actual,outer_observation=p4be_trace)
                        if p4bc_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BC']
                            actual=p4bc_binding
                            rows=p4bc_trace['rows']
                            assert actual['status']=='PASS_P4BC_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4bc_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BC']=dict(**actual,outer_observation=p4bc_trace)
                        if p4bb_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BB']
                            actual=p4bb_binding
                            rows=p4bb_trace['rows']
                            assert actual['status']=='PASS_P4BB_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4bb_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BB']=dict(**actual,outer_observation=p4bb_trace)
                        if p4ba_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4BA']
                            actual=p4ba_binding
                            rows=p4ba_trace['rows']
                            assert actual['status']=='PASS_P4BA_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4ba_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4BA']=dict(**actual,outer_observation=p4ba_trace)
                        if p4az_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AZ']
                            actual=p4az_binding
                            rows=p4az_trace['rows']
                            assert actual['status']=='PASS_P4AZ_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4az_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AZ']=dict(**actual,outer_observation=p4az_trace)
                        if p4av_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AV']
                            actual=p4av_binding
                            rows=p4av_trace['rows']
                            assert actual['status']=='PASS_P4AV_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4av_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AV']=dict(**actual,outer_observation=p4av_trace)
                        if p4at_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AT']
                            actual=p4at_binding
                            rows=p4at_trace['rows']
                            assert actual['status']=='PASS_P4AT_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4at_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AT']=dict(**actual,outer_observation=p4at_trace)
                        if p4ar_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AR']
                            actual=p4ar_binding
                            rows=p4ar_trace['rows']
                            assert actual['status']=='PASS_P4AR_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4ar_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AR']=dict(**actual,outer_observation=p4ar_trace)
                        if p4aq_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AQ']
                            actual=p4aq_binding
                            rows=p4aq_trace['rows']
                            assert actual['status']=='PASS_P4AQ_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4aq_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AQ']=dict(**actual,outer_observation=p4aq_trace)
                        if p4ap_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AP']
                            actual=p4ap_binding
                            rows=p4ap_trace['rows']
                            assert actual['status']=='PASS_P4AP_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4ap_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AP']=dict(**actual,outer_observation=p4ap_trace)
                        if p4am_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AM']
                            actual=p4am_binding
                            rows=p4am_trace['rows']
                            assert actual['status']=='PASS_P4AM_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4am_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AM']=dict(**actual,outer_observation=p4am_trace)
                        if p4al_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AL']
                            actual=p4al_binding
                            rows=p4al_trace['rows']
                            assert actual['status']=='PASS_P4AL_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4al_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AL']=dict(**actual,outer_observation=p4al_trace)
                        if p4ak_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AK']
                            actual=p4ak_binding
                            rows=p4ak_trace['rows']
                            assert actual['status']=='PASS_P4AK_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4ak_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AK']=dict(**actual,outer_observation=p4ak_trace)
                        if p4aj_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AJ']
                            actual=p4aj_binding
                            rows=p4aj_trace['rows']
                            assert actual['status']=='PASS_P4AJ_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4aj_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AJ']=dict(**actual,outer_observation=p4aj_trace)
                        if p4ah_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AH']
                            actual=p4ah_binding
                            rows=p4ah_trace['rows']
                            assert actual['status']=='PASS_P4AH_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4ah_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AH']=dict(**actual,outer_observation=p4ah_trace)
                        if p4ag_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AG']
                            actual=p4ag_binding
                            rows=p4ag_trace['rows']
                            assert actual['status']=='PASS_P4AG_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4ag_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AG']=dict(**actual,outer_observation=p4ag_trace)
                        if p4af_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AF']
                            actual=p4af_binding
                            rows=p4af_trace['rows']
                            assert actual['status']=='PASS_P4AF_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4af_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AF']=dict(**actual,outer_observation=p4af_trace)
                        if p4ae_binding is not None:
                            assert p4ae_binding['status']=='PASS_P4AE_TERMINAL_FLAG_REFIT'
                            assert p4ae_binding['prefix_calls']==p4ae_binding['terminal_sites']==p4ae_binding['endpoint_records']==1
                            assert p4ae_binding['entry_live']==p4ae_trace['entries'] and len(p4ae_trace['entries'])==1
                            assert p4ae_binding['endpoint_live']==p4ae_trace['endpoints'] and len(p4ae_trace['endpoints'])==1
                            assert p4ae_trace['restored'] and max(p4ae_trace['entries']+p4ae_trace['endpoints'])<=890
                            pro4_events['P4AE']=dict(**p4ae_binding,outer_observation=p4ae_trace)
                        if p4ad_binding is not None:
                            assert p4ad_binding['status']=='PASS_P4AD_PREFIX_FLAG_REFIT' and p4ad_binding['prefix_calls']==1
                            assert p4ad_binding['slots']==list(range(17,31,2))
                            assert p4ad_binding['next_slots']==list(range(19,33,2))
                            assert p4ad_binding['linked_masks']==p4ad_trace['linked']==7
                            assert p4ad_binding['entry_live']==p4ad_trace['entries'] and len(p4ad_trace['entries'])==7
                            assert p4ad_trace['restored'] and max(p4ad_trace['entries'])<=890
                            pro4_events['P4AD']=dict(**p4ad_binding,outer_observation=p4ad_trace)
                        if p4ac_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4AC']
                            actual=p4ac_binding
                            rows=p4ac_trace['rows']
                            assert actual['status']=='PASS_P4AC_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4ac_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4AC']=dict(**actual,outer_observation=p4ac_trace)
                        if p4z_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4Z']
                            actual=p4z_binding
                            rows=p4z_trace['rows']
                            assert actual['status']=='PASS_P4Z_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4z_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4Z']=dict(**actual,outer_observation=p4z_trace)
                        if p4y_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4Y']
                            actual=p4y_binding
                            rows=p4y_trace['rows']
                            assert actual['status']=='PASS_P4Y_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4y_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4Y']=dict(**actual,outer_observation=p4y_trace)
                        if p4x_binding is not None:
                            from collections import Counter as ObservedQueries
                            owner=env.merge_modules['P4X']
                            actual=p4x_binding
                            rows=p4x_trace['rows']
                            assert actual['status']=='PASS_P4X_ELLIPTIC_QUERY' and actual['calls']==owner.EXPECTED and actual['terms']==owner.RANKS
                            assert p4x_trace['restored'] and len(rows)==sum(owner.EXPECTED.values())
                            assert all(ObservedQueries(r['q'] for r in rows if r['reverse']==rev)=={q:n//2 for q,n in owner.EXPECTED.items()} for rev in (False,True))
                            assert all(row['entry_live']<=890 and row['observed_raw'] in (None,owner.RANKS[row['q']]) for row in rows)
                            pro4_events['P4X']=dict(**actual,outer_observation=p4x_trace)
                        if p4w_binding is not None:
                            assert p4w_binding['status']=='PASS_P4W_ELLIPTIC_QUERY' and p4w_binding['calls']=={1076:4}
                            assert p4w_binding['terms']=={1076:183} and p4w_trace['restored']
                            rows_w=p4w_trace['rows']
                            assert len(rows_w)==4 and sum(row['reverse'] for row in rows_w)==2
                            assert all(row['q']==1076 and row['entry_live']<=890 and row['observed_raw'] in (None,183) for row in rows_w)
                            pro4_events['P4W']=dict(**p4w_binding,outer_observation=p4w_trace)
                        if p4v_binding is not None:
                            assert p4v_binding['status']=='PASS_P4V_LAST_SEED_GRAPH'
                            assert p4v_binding['extractions']==p4v_binding['calls']==1
                            assert p4v_binding['entry_live']==p4v_trace['entries'] and p4v_trace['entries']==[879]
                            assert p4v_trace['restored'] and max(p4v_trace['entries'])<=890
                            pro4_events['P4V']=dict(**p4v_binding,outer_observation=p4v_trace)
                        if p4u_binding is not None:
                            from collections import Counter as P4UCounter
                            expected_u=env.merge_modules['P4U'].EXPECTED
                            assert p4u_binding['status']=='PASS_P4U_LIFTED_QUERY_TENSORS' and p4u_binding['calls']==expected_u
                            assert p4u_binding['terms']==dict.fromkeys(expected_u,183)
                            assert len(p4u_trace['rows'])==60 and p4u_trace['restored']
                            assert all(P4UCounter(r['q'] for r in p4u_trace['rows'] if r['reverse']==rev)=={q:n//2 for q,n in expected_u.items()} for rev in (False,True))
                            assert all(r['entry_live']<=890 and r['observed_raw'] in (None,183) for r in p4u_trace['rows'])
                            pro4_events['P4U']=dict(**p4u_binding,outer_observation=p4u_trace)
                        if p4t_binding is not None:
                            assert p4t_binding['status']=='PASS_P4T_LIFTED_QUERY_TENSOR'
                            assert p4t_binding['calls']=={344:12} and p4t_binding['terms']=={344:183}
                            assert len(p4t_trace['rows'])==12 and p4t_trace['restored']
                            assert sum(r['reverse'] for r in p4t_trace['rows'])==6
                            assert all(r['q']==344 and r['T']==183 and r['entry_live']<=890 for r in p4t_trace['rows'])
                            pro4_events['P4T']=dict(**p4t_binding,outer_observation=p4t_trace)
                        if p4s_binding is not None:
                            assert p4s_binding['status']=='PASS_P4S_ENDPOINT_SCALAR_PHASE_GRAPH'
                            assert p4s_binding['key_returns']==1 and p4s_binding['calls']==2
                            assert p4s_binding['entry_live']==p4s_trace['entries'] and len(p4s_trace['entries'])==2
                            assert p4s_trace['restored'] and max(p4s_trace['entries'])<=890
                            pro4_events['P4S']=dict(**p4s_binding,outer_observation=p4s_trace)
                        if p4r_binding is not None:
                            assert p4r_binding['status']=='PASS_P4R_FIRST3_CHILD_NORM_GRAPH'
                            assert p4r_binding['first3_returns']==1 and p4r_binding['calls']==6
                            assert p4r_binding['entry_live']==p4r_trace['entries'] and len(p4r_trace['entries'])==6
                            assert p4r_trace['restored'] and max(p4r_trace['entries'])<=890
                            pro4_events['P4R']=dict(**p4r_binding,outer_observation=p4r_trace)
                        if p4q_binding is not None:
                            assert p4q_binding['status']=='PASS_P4Q_PADDED_PHASE_GRAPH'
                            assert sorted(p4q_binding['slots'])==list(range(18,33,2))
                            assert p4q_binding['slots']==p4q_trace['slots'] and p4q_trace['restored']
                            assert p4q_binding['peak_at_graph']==p4q_trace['peak_Q']<=890
                            pro4_events['P4Q']=dict(**p4q_binding,outer_observation=p4q_trace)
                        if p4p_binding is not None:
                            assert p4p_binding['status']=='PASS_P4P_GRAPH_ERASURE_AT_ACTUAL_KEY_AND_INNER_FINISH_CLOSINGS'
                            assert p4p_binding['counts']=={'key':25,'finish':16}
                            assert p4p_trace['calls']==41 and p4p_trace['restored']
                            assert p4p_trace['peak_Q']==p4p_binding['peak_at_graph']<=890
                            pro4_events['P4P']=dict(**p4p_binding,outer_observation=p4p_trace)
                        if p4b_binding is not None:
                            assert p4b_binding['status'] == 'PASS_P4B_CALL_LIFETIMES_AND_RESTORED_CONTEXT'
                            assert p4b_binding['ordinary_calls'] == 41 and p4b_binding['fallback_calls'] == 0
                            if args.census:
                                assert all(row['raw_T'] == 338 for row in p4b_binding['events'])
                            pro4_events['P4B'] = p4b_binding
                    if p4a_binding is not None:
                        assert p4a_binding['status'] == 'PASS_P4A_ALL_SCOPES_CLEAN_AND_ORIGINAL_OWNERS_RESTORED'
                        pro4_events['P4A'] = p4a_binding
        finally:
            restore68()
            restore()
        return pro4_events, binding_trace, contract, d68_rec
    p4ai_owner=env.merge_modules.get('P4AI')
    p4ai_context=(p4ai_owner.install(env,owner_sha256=PRO4_PINS['designp4ai_pro2_banked']) if p4ai_owner else nullcontext())
    with p4ai_context as p4ai_record, p4bl_full_source_context(env) as p4bl_endpoint, p4bm_full_source_context(env) as p4bm_endpoint, p4bn_full_source_context(env) as p4bn_endpoint:
        pro4_events, binding_trace, contract, d68_rec=p4ai_emit()
    if p4bl_endpoint is not None:
        rec=p4bl_endpoint
        assert rec['status']=='PASS_P4BL_FULL_SOURCE_ENDPOINT' and rec['restored']
        assert rec['scope']=='last_seed' and rec['selected']==2 and rec['products']==1
        row,=rec['events']
        actual=rec['caller_observations'][1]
        assert all(actual[k]==row[k] for k in actual) and row['source_restore_T']==0
        assert len(row['products'])==1 and len(set((*row['source'],*row['reciprocal'])))==24
        assert row['repaid_targets']==[p['target'] for p in row['products']]
        assert all(p['entry']==actual['entry']==879 and p['peak']==890 and p['raw_T'] in (44,None) for p in row['products'])
        pro4_events['P4BL']=rec
    if p4bm_endpoint is not None:
        rec=p4bm_endpoint
        assert rec['status']=='PASS_P4BM_FULL_SOURCE_ENDPOINT' and rec['restored']
        assert rec['scope']=='fold' and rec['selected']==1 and rec['products']==2
        row,=rec['events']
        actual=rec['caller_observations'][0]
        assert all(actual[k]==row[k] for k in actual) and row['source_restore_T']==0
        assert len(row['products'])==2 and len(set((*row['source'],*row['reciprocal'])))==24
        assert row['repaid_targets']==[p['target'] for p in row['products']]
        assert all(p['entry']==actual['entry']==879 and p['peak']==890 and p['raw_T'] in (44,None) for p in row['products'])
        pro4_events['P4BM']=rec
    if p4bn_endpoint is not None:
        rec=p4bn_endpoint
        assert rec['status']=='PASS_P4BN_FULL_SOURCE_ENDPOINT' and rec['restored']
        assert rec['scope']=='last_seed' and rec['selected']==1 and rec['products']==2
        row,=rec['events']
        actual=rec['caller_observations'][0]
        assert all(actual[k]==row[k] for k in actual) and row['source_restore_T']==0
        assert len(row['products'])==2 and len(set((*row['source'],*row['reciprocal'])))==24
        assert row['repaid_targets']==[p['target'] for p in row['products']]
        assert all(p['entry']==actual['entry']==879 and p['peak']==890 and p['raw_T'] in (44,None) for p in row['products'])
        pro4_events['P4BN']=rec
    if p4ai_record is not None:
        p4ai_owner.confirm(p4ai_record,env.merge_parts,P2.EXPECTED_Q)
        pro4_events['P4AI']=p4ai_record
    return_checks = merged_return_checks(env)
    d68_result = d68_checks(env, d68_rec, d66_events) if '68' in env.merge_modules else None
    if args.probe and '68A' in env.merge_parts:
        assert probe_counts['seam_outer_closing_with_inverse_61A']['calls'] == 1, probe_counts
    products = binding_trace['affine_proof']['norm_product_events']
    if '66A' in env.merge_parts:
        # Pro 2's affine135 owner is replaced for the whole emission: it and its norm-product owner see 0 calls;
        # 66A's owner takes exactly the 15 calls Pro 2's owner takes, at the same targets and residency.
        assert d66_events.get('restored_pro2_affine_owner_and_extraction2068') is True
        assert not affine_events and not products
        calls = d66_events['affine_66a_calls']
        slot31 = d66_events['slot31_66b_calls']
        assert len(calls) == 15 and Counter(row['targets'] for row in calls) == Counter({4: 14, 2: 1})
        assert all(row['entry_resident_Q'] == 865 for row in calls)
        if '66B' in env.merge_parts:
            norm = [row for row in calls if row['has_norm_mask12']]
            assert len(norm) == 1 and not norm[0]['has_constant'] and norm[0]['targets'] == 2, norm
            assert sum(1 for row in calls if row['has_constant'] and not row['has_norm_mask12']) == 14
            assert len(slot31) == 1
        else:
            assert all(row['has_constant'] and not row['has_norm_mask12'] for row in calls)
            assert not slot31
        affine_cut = None
    else:
        assert Counter(row['targets'] for row in affine_events) == Counter({4: 14, 2: 1})
        assert all(row['has_constant'] and row['entry_resident_Q'] == 865 and row['saving_T'] == 8
                   for row in affine_events)
        assert len(products) == 15 and all(row['raw_static_saving_T'] == 1 for row in products)
        affine_cut = sum(row['saving_T'] for row in affine_events) + sum(row['raw_static_saving_T'] for row in products)
    common.update(pro4_runtime_events=pro4_events, pro4_pins=PRO4_PINS if pro4_events else {})
    common.update(binding_trace=binding_trace, packet_binding=packet_events, actual_affine_calls=affine_events,
                  d66_runtime_events=d66_events, actual_affine_static_cut_T=affine_cut,
                  return_checks=return_checks, d68_checks=d68_result, contract=contract, stages=stages, probe_counts=probe_counts,
                  input_Q=840, return_Q=840)
    if args.census:
        resource = builder.report()
        if '66A' in env.merge_parts:
            assert all(row['actual_T'] == 231 for row in d66_events['affine_66a_calls'])
        else:
            assert all(row['actual_T'] == 252 for row in affine_events)
        ok = (resource['Q'], resource['live_Q']) == (P2.EXPECTED_Q, 840)
        if args.expected_raw_T is not None:
            ok = ok and resource['T'] == args.expected_raw_T
        report = dict(common, status='PASS_MERGED_COMPLETE_CENSUS' if ok else 'FAIL_MERGED_CENSUS',
                      classification='MEASURED_COMPLETE_FULL_EMIT_STATIC_AND_ALLOCATION_CENSUS_NO_NATIVE',
                      measured_raw_T=resource['T'], measured_Q=resource['Q'], resource=resource,
                      raw_static_cut_vs_pro2_eeb4_raw=PRO2_RAW_T-resource['T'], native_emitted=False)
    else:
        circuit = builder.finish_circuit()
        stats = circuit.operation_statistics()
        assert circuit.num_qubits == P2.EXPECTED_Q and 'Z_POW' not in stats
        if args.expected_raw_T is not None:
            assert stats.num_toffoli_like == args.expected_raw_T, (stats.num_toffoli_like, args.expected_raw_T)
        del builder
        gc.collect()
        import native_stream
        args.out.parent.mkdir(parents=True, exist_ok=True)
        _, stream = native_stream.transfer(circuit, args.out,
                                           args.receipt.with_name('raw_stream_compression.json'), 'compress')
        report = dict(common, status='EMITTED_MERGED_RAW_PENDING_FINISH_AND_CHECKS',
                      classification='MEASURED_COMPLETE_NATIVE_HASH_AND_COUNTS',
                      raw_static_T=stats.num_toffoli_like, Q=circuit.num_qubits, instructions=len(circuit),
                      bits=circuit.num_bits, stream=stream, native_emitted=True,
                      raw_static_cut_vs_pro2_eeb4_raw=PRO2_RAW_T-stats.num_toffoli_like)
    report['seconds'] = time.monotonic()-began
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({key: value for key, value in report.items() if key in (
        'status', 'parts', 'source_sha256', 'measured_raw_T', 'measured_Q', 'raw_static_T', 'Q',
        'raw_static_cut_vs_pro2_eeb4_raw', 'actual_affine_static_cut_T', 'probe_counts', 'stream', 'seconds')}),
        flush=True)
    assert report['status'].startswith(('PASS_', 'EMITTED_')), report['status']


if __name__ == '__main__':
    main()
