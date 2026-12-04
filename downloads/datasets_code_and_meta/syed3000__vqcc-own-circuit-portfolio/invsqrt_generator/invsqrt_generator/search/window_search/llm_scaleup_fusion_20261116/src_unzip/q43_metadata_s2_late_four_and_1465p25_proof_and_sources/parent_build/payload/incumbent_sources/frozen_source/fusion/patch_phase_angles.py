# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Apply own refitted ring26 angles, including an optional constant phase."""
from fractions import Fraction
import json
ANGLE_FILE=None

def apply(ctx):
    data=json.loads(ANGLE_FILE.read_text());angles=list(map(int,data['new_angles_units50']));assert len(angles)==34
    ctx.phase.BINDING.angles=tuple(angles[:33]+[0])
    endpoint=ctx.old.divider.phase_endpoint
    def changed(b,token):
        endpoint(b,token)
        if angles[33]%(1<<50):
            one=b.alloc_qubits(1)[0];b.x(one);b.z_pow(one,Fraction(2*angles[33],1<<50));b.x(one);b.free(one)
    ctx.old.divider.phase_endpoint=changed
