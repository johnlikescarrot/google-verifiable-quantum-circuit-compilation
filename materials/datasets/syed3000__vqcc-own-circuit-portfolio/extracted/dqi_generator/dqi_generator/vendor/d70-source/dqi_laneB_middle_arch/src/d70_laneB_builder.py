#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""DQI Lane B Clean-Room Whole-Decoder Builder (`d70_laneB_v1`, Q = 890, --pivots 3).

Stacks Lane B Wave-1 structural & algebraic upgrades (`70B1 + 70B2 + 70B3 + ALL183`)
onto the `d69_az_v2` baseline (`69H + 69I + P4AI + P4O + P4B..P4BN`), cutting `-3,500`
static & mean Toffolis (`363,629 -> 360,129` raw static T, `363,509 -> 360,009` post-pass T)
at unchanged `Q = 890` (`return_Q = 840`).
"""
from __future__ import annotations
from contextlib import contextmanager, nullcontext
from pathlib import Path
import inspect
import sys
import types

HERE = Path(__file__).resolve().parent
D69_WS = Path("/Users/asad.ali/Quantum-Kaggle/research/antigravity_dqi_d69_own_20261119")
PRO2_ROOT = D69_WS / "stage" / "pro2"
STRICT_P4BS = PRO2_ROOT / "merge_d68" / "strict_d68_p4bs.py"
ELLIPTIC_JSON = D69_WS / "results" / "d69_elliptic_remaining.json"

sys.path.insert(0, str(D69_WS / "src"))
sys.path.insert(0, str(HERE))
import mac_run  # noqa: E402

DEFAULT_D70_PARTS = (
    "61A", "62A", "62B", "62C", "63A", "65A", "66A", "66B", "67A", "67B", "68A", "68B",
    "P4B", "P4O", "P4P", "P4R", "P4S", "P4V", "P4AD", "P4AE", "P4AI", "P4BL", "P4BM", "P4BN",
    "69H", "69I", "ALL183", "70B1", "70B2", "70B3", "70B4", "70B5", "70B6",
)
WAVE3_D70_PARTS = (*DEFAULT_D70_PARTS, "70B7", "70A")


def load_strict_p4bs():
    assert "kickmix" not in sys.modules, "kickmix must not be imported before P2.configure()"
    sys.meta_path.insert(0, mac_run.DarwinKickmixFinder())
    src = STRICT_P4BS.read_text()
    target_chk = "assert all(row['actual_T'] == 231 for row in d66_events['affine_66a_calls'])"
    assert target_chk in src
    src = src.replace(
        target_chk,
        "assert all(row['actual_T'] in ((229, 230) if '70B3' in env.merge_parts else ((230,) if '69I' in env.merge_parts else (231,))) for row in d66_events['affine_66a_calls'])",
    )
    target_ch = "assert rec['can_hold']['25:True'] == 15, rec['can_hold']"
    assert target_ch in src
    src = src.replace(
        target_ch,
        "assert rec['can_hold']['25:True'] == (1 if '70B3' in env.merge_parts else 15), rec['can_hold']",
    )
    target_mm = "assert rec['masked_mul_max_helpers'] == Counter({11: 12}), rec['masked_mul_max_helpers']"
    assert target_mm in src
    src = src.replace(
        target_mm,
        "assert (set(rec['masked_mul_max_helpers']) <= {11, 12} and sum(rec['masked_mul_max_helpers'].values()) == 12) if '70A' in env.merge_parts else (rec['masked_mul_max_helpers'] == Counter({11: 12})), rec['masked_mul_max_helpers']",
    )
    target_emit = "                                        contract = env.Full.Full.emit(builder, words, masks, env.pipeline, env.key, stage)"
    assert target_emit in src
    src = src.replace(
        target_emit,
        "                                        contract = _d70_run_full_emit(env, pro4_events, builder, words, masks, stage)",
    )
    mod = types.ModuleType("strict_d68_p4bs")
    mod.__file__ = str(STRICT_P4BS)
    sys.modules["strict_d68_p4bs"] = mod
    exec(compile(src, str(STRICT_P4BS), "exec"), mod.__dict__)
    return mod


def main():
    S68P4 = load_strict_p4bs()
    EXTRA_PARTS = ("69H", "69I", "ALL183", "70B1", "70B2", "70B3", "70B4", "70B5", "70B6", "70B7", "70A")
    S68P4.PARTS = tuple([*S68P4.PARTS, *EXTRA_PARTS])
    for p in EXTRA_PARTS:
        S68P4.MAP_CHANGES[p] = set()
        S68P4.OTHER_CHANGES[p] = set()

    def _d70_run_full_emit(env, pro4_events, builder, words, masks, stage):
        D70 = env.merge_modules["70"]
        d70_ev = {}
        use_70b4 = "70B4" in env.merge_parts
        use_70b5 = "70B5" in env.merge_parts
        use_70b6 = "70B6" in env.merge_parts
        use_70b7 = "70B7" in env.merge_parts
        use_70a = "70A" in env.merge_parts
        ctx_183 = (
            D70.install_all_183_elliptic_tensors(env.key, S68P4.load_pro4, ELLIPTIC_JSON)
            if "ALL183" in env.merge_parts
            else nullcontext()
        )
        ctx_70b1 = (
            D70.install_70b1_first3_shear(d70_ev, use_70b4=use_70b4, use_70b5=use_70b5)
            if "70B1" in env.merge_parts
            else nullcontext()
        )
        ctx_70b2 = D70.install_70b2_phase_quotients12(d70_ev) if "70B2" in env.merge_parts else nullcontext()
        ctx_70b6 = D70.install_70b6_converter_upgrades(env, d70_ev) if use_70b6 else nullcontext()
        ctx_70b7 = (
            D70.install_70b7_endpoint_seed_fold(env.merge_modules["70B7_MUX"], d70_ev)
            if use_70b7
            else nullcontext()
        )
        ctx_70a = (
            env.merge_modules["70A"].install_70a_pure_converter_cuts(env, d70_ev)
            if use_70a
            else nullcontext()
        )
        with ctx_183 as c183, ctx_70b1, ctx_70b2, ctx_70b6, ctx_70a, ctx_70b7:
            contract = env.Full.Full.emit(builder, words, masks, env.pipeline, env.key, stage)
        if c183 is not None:
            pro4_events["ALL183_total_calls"] = sum(c183.values())
        if "70B1" in env.merge_parts:
            assert d70_ev.get("d70b1_prefix_calls") == 1 and d70_ev.get("d70b1_closing_calls") == 1, d70_ev
            if use_70b5:
                assert d70_ev.get("d70b5_ep0_value_only_calls") == 6, d70_ev
            pro4_events["70B1"] = dict(
                prefix_calls=1,
                closing_calls=1,
                use_70b4=use_70b4,
                use_70b5=use_70b5,
                prefix_bulk_T=d70_ev.get("d70b1_prefix_bulk_T"),
                closing_bulk_T=d70_ev.get("d70b1_closing_bulk_T"),
                ep0_value_only_calls=d70_ev.get("d70b5_ep0_value_only_calls", 0),
            )
        if "70B2" in env.merge_parts:
            calls = d70_ev.get("d70b2_pq12_calls", [])
            assert len(calls) == 15 and all(r["cap"] == 13 and r["T"] in (76, None) for r in calls), calls
            pro4_events["70B2"] = dict(calls=len(calls), cap=13, T_per_call=76, net_saved_T=30)
        if use_70b6:
            wfr_h = d70_ev.get("wfr_70b6_rhs_helpers", [])
            wth_h = d70_ev.get("wth_70b6_kx0", [])
            assert len(wfr_h) == 12 and len(wth_h) == 12, (wfr_h, wth_h)
            pro4_events["70B6"] = dict(wfr_rhs_helpers=wfr_h, wth_kx0=wth_h)
        if use_70b7:
            ev7 = d70_ev.get("70B7", {})
            assert ev7 == dict(seed_cube_calls=1, pad_fwd_calls=1, pad_cls_calls=1, zero_phase_repaid=1), ev7
            pro4_events["70B7"] = ev7
        if use_70a:
            pro4_events["70A"] = dict(
                erase_inverse_70a2_calls=d70_ev.get("erase_inverse_70a2_calls", 0),
                wth_70a1_ky1=d70_ev.get("wth_70a1_ky1", []),
            )
        return contract

    S68P4._d70_run_full_emit = _d70_run_full_emit

    orig_configure = S68P4.configure
    orig_d66_binding = S68P4.d66_binding

    def configure_d70(parts):
        extra_sel = [p for p in EXTRA_PARTS if p in parts]
        base_parts = [p for p in parts if p not in EXTRA_PARTS]
        if "69H" in extra_sel:
            assert "P4D" not in base_parts and "P4Q" not in base_parts
            assert {"62C", "P4B"} <= set(base_parts)
        if "69I" in extra_sel:
            assert {"66A", "P4B"} <= set(base_parts)
        if "70B3" in extra_sel:
            assert "69I" in extra_sel and "66B" in base_parts

        env = orig_configure(base_parts)
        import design69_upgrade as D69
        import d70_laneB_upgrades as D70

        env.merge_modules["69"] = D69
        env.merge_modules["70"] = D70
        if "69H" in extra_sel:
            env.merge_modules["69H_P4D_HELPER"] = S68P4.load_pro4("designp4d_early_padding_return")
        if "70B7" in extra_sel:
            import importlib.util

            mux_path = PRO2_ROOT / "pro4_parts" / "designp4aa_retired_mux_primitives.py"
            spec_m = importlib.util.spec_from_file_location("_d70b7_mux", mux_path)
            mux_mod = importlib.util.module_from_spec(spec_m)
            spec_m.loader.exec_module(mux_mod)
            env.merge_modules["70B7_MUX"] = mux_mod
        if "70A" in extra_sel:
            import d70_laneA_upgrades as D70A

            env.merge_modules["70A"] = D70A

        env.merge_metadata["d70_laneB_wave1"] = dict(
            d70_upgrades_sha256=S68P4.sha(D70.__file__),
            d70_builder_sha256=S68P4.sha(__file__),
            d70_laneA_sha256=(S68P4.sha(env.merge_modules["70A"].__file__) if "70A" in extra_sel else None),
            selected_extra_parts=extra_sel,
        )
        env.merge_parts = tuple([*env.merge_parts, *extra_sel])
        return env

    def d66_binding_d70(env, events):
        if "69H" not in env.merge_parts and "69I" not in env.merge_parts:
            return orig_d66_binding(env, events)

        D69 = env.merge_modules["69"]
        D70 = env.merge_modules["70"]

        @contextmanager
        def ctx():
            D66 = env.merge_modules["66"]
            P4B = env.merge_modules["P4B"]
            orig_make_66a = D66.make_d66a_phase_affine_quotient
            use_70b3 = "70B3" in env.merge_parts
            paq_holder = {}

            if "69I" in env.merge_parts:
                def make_compat(ArMod, event_sink=None):
                    if use_70b3:
                        fn = D70.make_d70b3_paq_69i(ArMod, D69, P4B, event_sink=event_sink)
                        paq_holder["fn"] = fn
                        return fn
                    return D69.make_d69i_phase_affine_quotient(ArMod, P4B, event_sink=event_sink)
                D66.make_d66a_phase_affine_quotient = make_compat

            try:
                owner, name = S68P4.Hooks.sites(env, S68P4.Bank)[S68P4.Hooks.AFFINE_ENTRY]
                assert owner is env.key.P.Seam.Div.A
                pro2_owner = getattr(owner, name)
                changed_mod = sys.modules.get("owned_submitted_reciprocal_extraction2068")
                lp, lc = (changed_mod.late_prefix, changed_mod.late_closing) if changed_mod is not None else (None, None)
                D68 = env.merge_modules.get("68")
                binding = D68.runtime_binding_66_with_68w if D68 is not None else D66.runtime_binding
                with binding(env, "66A" in env.merge_parts, "66B" in env.merge_parts, events):
                    ctx_69h = D69.install_69h(env) if "69H" in env.merge_parts else nullcontext()
                    ctx_70b3 = (
                        D70.install_70b3_packet_closings(owner, paq_holder["fn"], events)
                        if use_70b3
                        else nullcontext()
                    )
                    with ctx_69h as h_events, ctx_70b3:
                        yield events
                    if h_events is not None:
                        events["d69h_padded_closing_calls"] = h_events["calls"]
                assert getattr(owner, name) is pro2_owner
                if changed_mod is not None:
                    assert changed_mod.late_prefix is lp and changed_mod.late_closing is lc
                events["restored_pro2_affine_owner_and_extraction2068"] = True
            finally:
                D66.make_d66a_phase_affine_quotient = orig_make_66a

        return ctx()

    S68P4.configure = configure_d70
    S68P4.d66_binding = d66_binding_d70
    S68P4.main()


if __name__ == "__main__":
    main()
