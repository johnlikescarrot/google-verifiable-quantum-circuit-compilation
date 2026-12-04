"""Load mrmeows round17 phase-stage modules with every round17 patch installed (no full build).

Usage: import r17_env; r17_env.setup()  -> returns dict of modules.
"""
import os, sys, importlib.util
from pathlib import Path
ROOT = Path('/home/omen/vqcwork/q870/r17')
PATCHES = [
 'round13/extraction/norm_guard_scaling.py',
 'round13/phase/top_quotient.py',
 'round13/conversion/banded_conversion.py',
 'improvements/conversion/gap_polynomial_conversion.py',
 'improvements/phase/encoded_gap.py',
 'improvements/extraction/extraction_improvements.py',
 'improvements/root/fast_mask_projection.py',
 'round14/conversion/cyclic_gap_conversion.py',
 'round14/phase/central_middle.py',
 'round14/extraction/gold5_extraction.py',
 'round14/extraction/direct_gold5.py',
 'round15/phase/inner_norm_guard.py',
 'round15/conversion/rational_gap_conversion.py',
 'round15/history/affine_history.py',
 'round15/phase/constant_equality.py',
 'round15/extraction/gold17_extraction.py',
 'round16/pointerfree_patch.py',
 'round17/streamed_marker_history.py',
]
_done = None


def setup():
    global _done
    if _done:
        return _done
    os.environ['DQI_WORKSPACE'] = str(ROOT)
    source = ROOT/'recovered/round12/circuit_sources'
    official = ROOT/'decoder/lab/official'
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(source), str(official/'kickmix'), str(official/'dqi')]
    import round12_dqi, runtime, hankel_half, cyclic_gold  # noqa: F401
    sys.path[:0] = [str(official/'kickmix'), str(official/'verifiers'), str(official/'verifiers/dqi')]
    for i, rel in enumerate(PATCHES):
        path = (ROOT/rel).resolve()
        sys.path.insert(0, str(path.parent))
        spec = importlib.util.spec_from_file_location(f'dqi_patch_{i}_{path.stem}', path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        installed = module.install()
        if hasattr(installed, '__enter__'):
            installed.__enter__()
    from round11_dqi import install_inverses
    install_inverses()
    round12_dqi.install_own_reused_scaling()
    import central_circuit, inplace_poly
    _done = dict(runtime=runtime, hankel_half=hankel_half, C=central_circuit, poly=inplace_poly)
    return _done
