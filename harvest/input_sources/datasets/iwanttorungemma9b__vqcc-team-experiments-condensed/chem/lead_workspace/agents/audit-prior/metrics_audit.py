"""Audit lambda_eff floor + brot=7 naive claim + spectral floor plausibility.
Uses verifier modules read-only (no modification)."""
import sys
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers')
import numpy as np
from dfthcsos.scoreinfra.reference import load_reference, check_fcidump, load_fixed_shifts, UPPER_ENERGY
from dfthcsos.scoreinfra.dfthc_math import evaluate_dfthc_angle_words
from dfthcsos.verify import native_inputs, LAMBDA_FLOOR, E_GAP_FLOOR

BEST = '/workspaces/Quantum1/dfthcsos/submission.npz'
nz = np.load(BEST)
words, edges = nz['angle_words'], nz['tree_edges']
fac = {k: nz[k] for k in ['U', 'W', 'H2_I', 'H1_I', 'Hsym_lower']}
fac.update(load_fixed_shifts())
w, W, S, beta_1 = native_inputs(fac)
ref = load_reference(check_fcidump())
print('ecore', ref['ecore'], 'electrons', ref['electrons'], 'E_upper', UPPER_ENERGY)
print('beta_1', beta_1)
C0 = ref['ecore'] - ref['electrons'] * beta_1 - UPPER_ENERGY
print('C0 = ecore - eta*beta1 - Eupper =', C0)
floor = np.sqrt(E_GAP_FLOOR * C0)
print('floor sqrt(3.914898*C0) =', floor, '(lead: 46.786)')
m = evaluate_dfthc_angle_words(words, w, W, S, beta_1, ref, brot=8, tree_edges=edges, energy_upper=UPPER_ENERGY)
print('incumbent:', {k: m[k] for k in ['error_1', 'error_2', 'Lambda', 'E_SOS', 'E_gap', 'lambda_eff']})
print('Lambda - (C0+E_gap)/2 =', m['Lambda'] - (C0 + m['E_gap']) / 2, '(>=0 required by proof)')
print('margin over floor:', m['lambda_eff'] / floor - 1)

# brot=7 naive requantization (round to nearest 7-bit)
w7 = np.clip(np.round(words.astype(np.float64) / 2).astype(int) * 2, 0, 255) // 2
w7 = np.clip(w7, 0, 127).astype(np.int64)
m7 = evaluate_dfthc_angle_words(w7, w, W, S, beta_1, ref, brot=7, tree_edges=edges, energy_upper=UPPER_ENERGY)
print('brot7-round:', {k: m7[k] for k in ['error_1', 'error_2', 'Lambda', 'E_gap', 'lambda_eff']})
w7t = (words // 2).astype(np.int64)
m7t = evaluate_dfthc_angle_words(w7t, w, W, S, beta_1, ref, brot=7, tree_edges=edges, energy_upper=UPPER_ENERGY)
print('brot7-trunc error_2:', m7t['error_2'])
