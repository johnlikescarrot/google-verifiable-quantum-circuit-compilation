from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os
import shutil
import sys
import tempfile
from types import SimpleNamespace
import zipfile

os.environ['OPENBLAS_NUM_THREADS'] = '2'
os.environ['OMP_NUM_THREADS'] = '2'
import numpy as np
from scipy.optimize import linear_sum_assignment
from threadpoolctl import threadpool_limits

root = Path('/kaggle/input')
comp, = [p for p in root.glob('competitions/*') if p.name == 'google-verifiable-quantum-circuit-compilation']
work = Path(tempfile.mkdtemp(prefix='qcc-refit-'))
verifiers = Path(shutil.copytree(comp / 'verifiers', work / 'verifiers'))
sys.path[:0] = [str(comp / 'kickmix'), str(verifiers)]
os.chdir(verifiers)
from dfthcsos import verify as chem
from dfthcsos.scoreinfra import dfthc_math as formula

pipeline = SimpleNamespace(formula=formula, save=print)
SCALE = np.array([.02, .02, .15, .001])
TOLERANCE = 1e-10

def model(base, before, words, tree, smoothing="compact"):
    v = pipeline.formula.reconstruct_u_vectors(words / 64, tree)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    q, orbitals = pipeline.formula.split_u_vectors(v, base.w)
    count = q.shape[1]
    identity = np.eye(count)
    a, b = np.tril_indices(count)
    multiplier = np.where(a == b, 1., np.sqrt(2.))
    reference = base.ref
    h1_start = reference["oei"] - .5 * np.einsum("prrq->pq", reference["tei"])
    h1_start = h1_start - .5 * reference["electrons"] * base.S + base.beta_1 * identity
    gap_constant = base.energy_upper - reference["ecore"] + reference["electrons"] * base.beta_1
    basis = orbitals[..., a] * orbitals[..., b] * multiplier
    target = reference["tei"][a[:, None], b[:, None], a, b]
    target += .5 * (base.S[a, b][:, None] * identity[a, b] + identity[a, b][:, None] * base.S[a, b])
    target *= multiplier[:, None] * multiplier
    target_norm = float(np.sum(target * target))
    weighted = basis @ target
    correction = 0.
    held = None
    if smoothing == "relative":
        widths = np.maximum(np.abs(base.w).sum(axis=1), .05)
        widths = widths[:, None, :] / np.median(widths)
    else:
        widths = 1.

    def evaluate(z, epsilon, compute_gradient=True):
        nonlocal held
        w, h2 = z[:, :-1], z[:, -1]
        shift = h2 - w.sum(axis=1)
        xx = w.swapaxes(1, 2) @ basis
        flat = xx.reshape(-1, len(a))
        cross = (w.swapaxes(1, 2) @ weighted).reshape(flat.shape)
        gram = flat @ flat.T
        error2 = np.sqrt(target_norm + np.sum(gram * gram) - 2 * np.sum(cross * flat) + correction)
        reduced = (shift.ravel() @ flat) / multiplier
        h1 = h1_start.copy()
        h1[a, b] -= reduced
        off = a != b
        h1[b[off], a[off]] -= reduced[off]
        eig, vectors = np.linalg.eigh(h1)
        if held is None:
            held = int(np.argmin(np.abs(eig)))
        rows, cols = linear_sum_assignment(-abs(q @ vectors))
        matched = np.empty_like(eig)
        matched[rows] = eig[cols]
        residue = h1 - (q.T * matched) @ q
        error1 = np.linalg.norm(residue)

        absolute = np.abs(z)
        if epsilon:
            width = epsilon * widths
            if smoothing == "pseudohuber":
                radius = np.hypot(z, width)
                smooth = radius - width
                norm_gradient = z / radius
            else:
                within = absolute < width
                smooth = np.where(within, .5 * (z * z / width + width), absolute)
                norm_gradient = np.clip(z / width, -1., 1.)
        else:
            smooth = absolute
            norm_gradient = np.sign(z)
        norms = smooth.sum(axis=1)
        spectral_norm = np.abs(eig).sum() - abs(eig[held])
        normalization = spectral_norm + .25 * np.sum(norms * norms)
        gap = gap_constant + spectral_norm - eig.sum() + .5 * np.sum(shift * shift)
        effective = np.sqrt(gap * (2 * normalization - gap))
        values = np.array([effective, error1, error2, gap, eig[held]])
        if not compute_gradient:
            return values, None

        def propagate(matrix, explicit):
            packed = matrix[a, b] * multiplier
            direction = xx @ packed
            dw = (direction - explicit)[:, None, :] - (basis @ packed)[:, :, None] * shift[:, None, :]
            return np.concatenate((dw, (explicit - direction)[:, None, :]), axis=1)

        error_gradient = (2 / error2) * (gram @ flat - cross)
        error2_grad = np.concatenate((basis @ error_gradient.reshape(xx.shape).swapaxes(1, 2),
                                      np.zeros_like(h2[:, None])), axis=1)
        sensitivities = np.empty_like(eig)
        sensitivities[cols] = np.einsum("ij,ij->i", q @ residue, q)[rows]
        error1_grad = (residue - (vectors * sensitivities) @ vectors.T) / error1
        sign = np.sign(eig)
        sign[held] = 0
        signed_matrix = (vectors * sign) @ vectors.T
        lambda_grad = propagate(signed_matrix, 0.) + .5 * norms[:, None, :] * norm_gradient
        gap_grad = propagate(signed_matrix - identity, shift)
        effective_grad = (gap * lambda_grad + (normalization - gap) * gap_grad) / effective
        return values, np.stack((effective_grad, propagate(error1_grad, 0.), error2_grad, gap_grad,
                                 propagate(np.outer(vectors[:, held], vectors[:, held]), 0.)))

    start = np.concatenate((base.w, base.params["H2_I"][:, None]), axis=1)
    metric = before["metrics"]
    true = np.array([metric[x] for x in ("lambda_eff", "error_1", "error_2", "E_gap")])
    actual, _ = evaluate(start, 0., False)
    assert np.allclose(actual[:4], true, rtol=2e-7, atol=1e-9) and abs(actual[-1]) < 1e-8, (actual, true)
    correction = true[2]**2 - actual[2]**2
    return evaluate, start

def project_start(evaluate, point, targets):
    for _ in range(10):
        values, gradient = evaluate(point, 0.)
        residual = (values[1:] - targets) / SCALE
        if np.max(np.abs(residual)) <= TOLERANCE:
            return point
        jacobian = gradient[1:].reshape(4, -1) / SCALE[:, None]
        point = point - (jacobian.T @ np.linalg.solve(jacobian @ jacobian.T, residual)).reshape(point.shape)
    raise ValueError("The scored weights could not be restored to the four constraints")

def quasi_newton(gradient, history):
    direction = gradient.copy()
    coefficients = []
    for step, change, curvature in reversed(history):
        value = step @ direction / curvature
        coefficients.append(value)
        direction -= value * change
    if history:
        _, change, curvature = history[-1]
        direction *= curvature / (change @ change)
    else:
        direction *= 1e-4 / max(np.abs(direction).max(), 1e-12)
    for (step, change, curvature), value in zip(history, reversed(coefficients)):
        direction += step * (value - change @ direction / curvature)
    return -direction

def optimize(evaluate, start, target, report,
             schedule=((1e-7, 140), (3e-8, 180), (1e-8, 180), (3e-9, 120), (1e-9, 160))):
    point = project_start(evaluate, start, target)
    exact = float(evaluate(point, 0., False)[0][0])
    best = exact, point.copy()
    for epsilon, steps in schedule:
        history = []
        previous = None
        for iteration in range(steps):
            values, gradient = evaluate(point, epsilon)
            jacobian = gradient[1:].reshape(4, -1) / SCALE[:, None]
            inverse = np.linalg.solve(jacobian @ jacobian.T, jacobian).T
            flat_gradient = gradient[0].ravel()
            tangent = flat_gradient - inverse @ (jacobian @ flat_gradient)
            if previous is not None:
                step, change = point.ravel() - previous[0], tangent - previous[1]
                curvature = step @ change
                if curvature > 1e-19:
                    history = [*history[-11:], (step, change, curvature)]
            direction = quasi_newton(tangent, history)
            direction -= inverse @ (jacobian @ direction)
            if direction @ tangent >= 0:
                break
            slope = direction @ tangent
            for trial in range(14):
                alpha = .5**trial
                proposed = point + (alpha * direction).reshape(point.shape)
                for _ in range(9):
                    fit, _ = evaluate(proposed, epsilon, False)
                    remaining = (fit[1:] - target) / SCALE
                    if not np.isfinite(remaining).all() or np.max(np.abs(remaining)) > .03:
                        break
                    if np.max(np.abs(remaining)) <= TOLERANCE:
                        break
                    proposed -= (inverse @ remaining).reshape(point.shape)
                if np.max(np.abs(remaining)) <= TOLERANCE and fit[0] < values[0] + 1e-4 * alpha * slope:
                    break
            else:
                if not history:
                    break
                history, previous = [], None
                continue
            previous = point.ravel(), tangent
            point = proposed
            exact = float(evaluate(point, 0., False)[0][0])
            if exact < best[0]:
                best = exact, point.copy()
            if iteration % 25 == 0:
                print("Pinned refit", epsilon, iteration, "best", best[0], flush=True)
        report["polish"].append({"smoothing": epsilon, "best_lambda_eff": best[0]})
        pipeline.save(report)
    return best

member = 'dfthcsos/submission.npz'
expected = '738527f3287ca96d8083c56514931e71eed9496be7dadbdc3b400f6dbb3ca137'
def exact(p):
    if p.stat().st_size != 151346060:
        return False
    with zipfile.ZipFile(p) as bundle:
        return member in bundle.namelist() and sha256(bundle.read(member)).hexdigest() == expected

archive, = [p for p in root.rglob('submission.zip') if exact(p)]
chemistry = work / 'chemistry'
chemistry.mkdir()
with zipfile.ZipFile(archive) as source:
    for name in source.namelist():
        if name.startswith('dfthcsos/') and not name.endswith('/'):
            (chemistry / Path(name).name).write_bytes(source.read(name))

factor = chemistry / 'submission.npz'
inputs = chem.load_inputs(factor)
edges = chem.load_tree_edges(None, chemistry)
seeds = (14573, 82749)
with threadpool_limits(limits=2):
    initial = chem.evaluate_circuits(inputs, chem.load_circuits(chemistry), edges, seed=seeds[0])
    evaluate, point = model(inputs, initial, initial['angle_words'], edges)
    target = np.array([.02 - 7.5e-12, .02 - 7.5e-12, chem.E_GAP_FLOOR + 8e-11, 0.])
    with np.load(factor, allow_pickle=False) as data:
        arrays = {key: data[key] for key in data.files}

    def candidate(params):
        updated = {**arrays, 'W': params[:, :-1], 'H2_I': params[:, -1]}
        reports = [chem.verify(chemistry, factorization=updated, tree_edges=edges, seed=s) for s in seeds]
        if all(r['status'] == 'PASS' for r in reports):
            return updated, [r['score'] for r in reports]
        return None

    candidates = [project_start(evaluate, point, target)]
    try:
        _, refined = optimize(evaluate, candidates[0], target, {'polish': []}, ((2e-9, 20), (5e-10, 22)))
        candidates.append(refined)
    except (np.linalg.LinAlgError, RuntimeError) as error:
        print('Optimization step stopped:', error)
    accepted = [trial for params in candidates if np.any(params != point)
                and (trial := candidate(params)) is not None]
    assert accepted, 'No distinct refit passed the native chemistry verifier.'
    best, costs = min(accepted, key=lambda x: max(x[1]))
print('Refit margin', 7.5e-12, 'native costs', costs)
buffer = BytesIO()
np.savez(buffer, **best)
with zipfile.ZipFile(archive) as source, zipfile.ZipFile('/kaggle/working/submission.zip', 'w',
                                                       compression=zipfile.ZIP_DEFLATED, compresslevel=5) as dest:
    assert len(source.namelist()) == len(set(source.namelist())) == 18
    for item in source.infolist():
        if item.filename == member:
            dest.writestr(member, buffer.getvalue())
        else:
            with source.open(item) as a, dest.open(item.filename, 'w', force_zip64=True) as b:
                shutil.copyfileobj(a, b, length=8 << 20)


# %%

from pathlib import Path as _proof_path
import hashlib as _proof_hash, json as _proof_json
_proof_file = _proof_path('/kaggle/working') / 'submission.zip'
assert _proof_file.is_file() and _proof_file.stat().st_size > 0
with _proof_file.open('rb') as _proof_handle:
    _proof_sha = _proof_hash.file_digest(_proof_handle, 'sha256').hexdigest()
_proof_doc = dict(tag='1207-drain-qcc-05-379019360', filename=_proof_file.name, sha256=_proof_sha, size=_proof_file.stat().st_size)
_proof_file.with_name('000-campaign-proof.json').write_text(_proof_json.dumps(_proof_doc))
print(_proof_doc)