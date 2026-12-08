"""Shared pytest configuration.

``Diag Tests`` and ``CI`` install ``pip install -e .`` (no competition bundle),
then run the suite.  Integration tests that touch the official verifier sources
skip when ``downloads/competition/verifiers`` is absent — but in ``Diag Tests``
that directory *is* restored from the Actions cache, only its absolute path is
not on ``sys.path``, so every ``from dfthcsos.scoreinfra...`` import failed and
the run reported 4 spurious failures.

Putting the verifier package root on ``sys.path`` once, here, makes those tests
either import cleanly or hit their intended ``pytest.skip``.  It is a no-op when
the bundle is not present.
"""

from __future__ import annotations

import sys
from pathlib import Path

_VERIFIER_ROOT = Path(__file__).resolve().parents[1] / "downloads" / "competition" / "verifiers"
if _VERIFIER_ROOT.is_dir() and str(_VERIFIER_ROOT) not in sys.path:
    sys.path.insert(0, str(_VERIFIER_ROOT))


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    """Report how the integration layer was gated (diagnosability, not control flow).

    A cached-but-partial ``downloads/competition`` cache makes a handful of
    tests skip; printing the probe result once per run saves a round trip to the
    Actions log when interpreting the tally.
    """
    root = Path(__file__).resolve().parents[1]
    ver = root / "downloads" / "competition" / "verifiers"
    kick = root / "downloads" / "competition" / "kickmix" / "kickmix.so"
    print(
        "\n[vqcc-conftest] python=%s.%s verifiers_dir=%s dfthcsos_scoreinfra=%s kickmix.so=%s"
        % (
            sys.version_info[0],
            sys.version_info[1],
            ver.is_dir(),
            (ver / "dfthcsos" / "scoreinfra").is_dir(),
            kick.is_file(),
        )
    )
