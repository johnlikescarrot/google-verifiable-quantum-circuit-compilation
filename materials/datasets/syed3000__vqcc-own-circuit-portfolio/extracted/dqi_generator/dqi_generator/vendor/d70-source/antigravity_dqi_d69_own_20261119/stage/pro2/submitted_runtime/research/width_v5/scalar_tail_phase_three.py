# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Standalone closing n1 scalar tail with a three-target joint phase.

The first reciprocal and its one quantum-value division are unchanged.
The final reciprocal only pays masks for beta multiplication of A[-1]
and the two RHS heads. All three outputs survive unchanged until return.
"""
import transpose14_core as C
import quotient_phase_three as Phase

ORIGINAL_SCALAR_SLOT=C.scalar_slot
CALLS=[]


def scalar_slot(builder,A,B,rhss,monic,inverse,previous,context=None,closing=False):
    if monic or inverse or not closing or context is None:
        return ORIGINAL_SCALAR_SLOT(builder,A,B,rhss,monic,inverse,previous,context,closing)
    assert len(A)==2 and len(B)==1 and len(rhss)==2 and all(len(rhs)==1 for rhs in rhss)
    heads=[rhs[0] for rhs in rhss];beta=B[0]
    reciprocal=C.compact_inverse_twelve(builder,beta)
    C.accept_debt(builder,reciprocal,1,context,True)
    C.scale(builder,heads,beta,reciprocal,False)
    C.scale(builder,[A[-1]],beta,reciprocal,True)
    debt=C.erase_inverse_word(builder,beta,reciprocal,True)
    C.local(builder,A,B,rhss,previous,False,context,True)
    Phase.multiply_closing(builder,[A[-1],*heads],beta,debt)
    CALLS.append(dict(n=1,closing=True,old_static_T=218,new_static_T=215,static_saving_T=3))


def install():
    assert C.scalar_slot is ORIGINAL_SCALAR_SLOT or C.scalar_slot is scalar_slot
    assert C.paired_scale is Phase.Base
    C.scalar_slot=scalar_slot
    return CALLS
