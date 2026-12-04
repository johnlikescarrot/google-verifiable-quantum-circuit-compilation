# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Numerical root11 coefficient interpolation and correction definitions."""
import numpy as np


def coefficient_table(model,kernel='bounded',A=None,S=None):
    v=np.arange(2048,dtype=np.int64)
    A=np.asarray(model['A'] if A is None else A,np.int64)[v>>4]
    S=np.asarray(model['S'] if S is None else S,np.int64)[v>>4]
    if kernel=='single':return A+(S*(15-2*(v&15))+8)//16
    assert kernel=='bounded'
    low=A&127
    for i in range(4):
        shift=3-i;sig=(v>>i)&1;source=S>>(shift+1)
        carry=(((S>>shift)&1)*(1-sig)+((S>>(shift-1))&1)*sig) if shift else (1-sig)*(S&1)
        low=(low+(1-2*sig)*(source+carry))&127
    sig=(v>>3)&1;wrap=(((A>>6)&1)^sig)*(((low>>6)&1)^sig^1)
    high=((A>>7)+(1-2*sig)*wrap)&63
    return (high<<7)|low


def seed_table(C,mode='rounded'):
    v=np.arange(2048,dtype=np.int64);p=(v*(v+1)//2)&1
    if mode=='template':
        C=np.asarray(C,np.int64)
        return -((C+2048)>>12)-((C+1024)>>11)+(2*p-1)*((C+512)>>10)
    assert mode=='rounded'
    return np.rint((8*p-7)*np.asarray(C,np.int64)/4096).astype(np.int64)


def correction(u,kind):
    if kind=='none':return np.zeros_like(u)
    if kind=='quadratic':return (3*u*u+(1<<26))>>27
    assert kind in ('quartile','octile')
    shift=12 if kind=='quartile' else 11
    midpoint=((u>>shift)<<shift)+(1<<(shift-1))
    return (3*midpoint*midpoint+(1<<26))>>27
