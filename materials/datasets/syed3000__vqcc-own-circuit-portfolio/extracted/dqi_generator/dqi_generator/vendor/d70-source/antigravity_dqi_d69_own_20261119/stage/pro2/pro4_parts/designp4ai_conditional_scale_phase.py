# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Transpose classical field-product masks before the quantum multiplier selector."""
from functools import cache
import kickmix as km

@cache
def coefficients():
    field=km.GF2Field(12)
    return tuple(tuple(field.mul(1<<j,1<<k) for j in range(12)) for k in range(12))

class PrivateClassicalScratch:
    """The parity selector owns only choices. Clear those private bits before release."""
    def __init__(self,builder):
        self.builder=builder
    def __getattr__(self,name):
        return getattr(self.builder,name)
    def free(self,register):
        self.builder.bit_store(register,False)
        self.builder.free(register)

def _cond_scale_phase_b(builder,words,masks,mult_on_1,inv_on_1,ctrl_wire,max_helpers:int=12):
    from narrow_field130 import _selected_parity_ccz
    from tower_inverse import kernel,phase_product

    assert max_helpers>=8, f"Unsupported max_helpers={max_helpers}"
    pairs=tuple(zip(words,masks))
    # Match the reference's zip semantics for empty or unequal-length sequences.
    if not pairs:return
    inputs=[word for word,_ in pairs]
    for word,mask in pairs:
        phase_product(builder,word,mult_on_1,mask,kernel(12))
    selected=builder.alloc_bits(12*len(pairs))
    private=PrivateClassicalScratch(builder)
    builder.cx(mult_on_1,inv_on_1)
    for k,row in enumerate(coefficients()):
        builder.bit_store(selected,False)
        for i,(_,mask) in enumerate(pairs):
            for j,col in enumerate(row):
                for bit in range(12):
                    if col>>bit&1:
                        builder.cx(mask[bit],selected[12*i+j])
        _selected_parity_ccz(private,ctrl_wire,inv_on_1[k],inputs,selected)
    builder.cx(mult_on_1,inv_on_1)
    builder.bit_store(selected,False)
    builder.free(selected)
    for _,mask in pairs:
        builder.free(mask)
