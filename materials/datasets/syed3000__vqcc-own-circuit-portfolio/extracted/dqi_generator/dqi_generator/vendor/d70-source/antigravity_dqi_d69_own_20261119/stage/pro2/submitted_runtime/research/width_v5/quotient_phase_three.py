# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Three target masks and one inverse mask in the existing62-T phase.

All coefficient selection and merging is classically controlled Clifford
arithmetic. The quantum phase primitive is exactly the production paired62
provider. Its zero-numerator branch remains the exact27-T classical phase.
"""
from fractions import Fraction
import paired_phase62 as Base
from quantum_reciprocal import xor_linear
from tower_inverse import xor_product


def record_uniform_hmr_event(name,conditional_t,mask_bits):
    return None


def expected_fresh_T():
    return Fraction(62)-Fraction(35,1<<36)-Fraction(27,1<<48)


def quotient_phases(builder,factor,targets,inverse_mask):
    assert len(targets)==3 and len(factor)==len(inverse_mask)==12
    words=[target for target,mask in targets]
    assert all(len(target)==len(mask)==12 for target,mask in targets)
    assert len(set([*factor,*[q for word in words for q in word]]))==48
    polynomial,tower=Base.trace_columns()
    coefficients=[Base.classical_word(builder) for _ in targets]
    alpha=Base.classical_word(builder)
    for (_,mask),coefficient in zip(targets,coefficients):xor_linear(builder,mask,coefficient,polynomial)
    xor_linear(builder,inverse_mask,alpha,tower)
    active=Base.classical_word(builder,1)
    builder.bit_store(active[0],True,control=Base.km.array([bit for coefficient in coefficients for bit in coefficient]))
    selectors=[]
    # If all coefficients vanish, these reversible swaps still cancel.
    # Otherwise the first position ends with a nonzero coefficient.
    for j in (1,2):
        first_active=Base.classical_word(builder,1)
        builder.bit_store(first_active[0],True,control=coefficients[0])
        swap=Base.classical_word(builder,1,True);builder.cx(first_active,swap)
        builder.push_condition(swap[0]);builder.swap(words[0],words[j]);builder.swap(coefficients[0],coefficients[j]);builder.pop_condition()
        selectors.append((j,swap,first_active))
    reciprocal,owned=Base.classical_inverse(builder,coefficients[0])
    builder.push_condition(active[0])
    Base.classical_scale(builder,words[0],coefficients[0],reciprocal)
    for word,coefficient in zip(words[1:],coefficients[1:]):xor_product(builder,word,coefficient,words[0])
    builder.cx(alpha,words[0])
    Base.phase_inverse_trace_twelve(builder,factor,words[0])
    builder.cx(alpha,words[0])
    for word,coefficient in reversed(list(zip(words[1:],coefficients[1:]))):xor_product(builder,word,coefficient,words[0])
    Base.classical_scale(builder,words[0],reciprocal,coefficients[0])
    builder.pop_condition()
    for word in owned:builder.free(word)
    for j,swap,first_active in reversed(selectors):
        builder.push_condition(swap[0]);builder.swap(coefficients[0],coefficients[j]);builder.swap(words[0],words[j]);builder.pop_condition()
        builder.free(swap);builder.free(first_active)
    builder.x(active);builder.push_condition(active[0])
    Base.phase_trace_classical27(builder,factor,alpha)
    builder.pop_condition()
    for word in [active,alpha,*coefficients]:builder.free(word)
    record_uniform_hmr_event('triple_dual62_exclusive_overlap',27,0)
    record_uniform_hmr_event('triple_dual62_rhs_zero',35,36)
    record_uniform_hmr_event('triple_dual62_all_masks_zero',27,48)


def multiply_closing(builder,words,factor,inverse_mask):
    assert len(words)==3
    masks=Base.scale_words(builder,words,factor,defer=True)
    quotient_phases(builder,factor,list(zip(words,masks)),inverse_mask)
    for mask in masks:builder.free(mask)
    builder.free(inverse_mask)
