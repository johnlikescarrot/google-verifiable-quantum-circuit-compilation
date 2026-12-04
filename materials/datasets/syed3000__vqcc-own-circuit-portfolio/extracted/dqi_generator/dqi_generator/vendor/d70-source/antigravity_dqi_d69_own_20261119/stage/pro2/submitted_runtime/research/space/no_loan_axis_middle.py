# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Production override for a retained arbitrary axis flag and independent carry.

The old sparse GF24 gauge condition flag1=>other0 is not assumed. The axis
flag is never read, written or loaned. Logical park/unpark bookkeeping is
kept solely for existing source assertions and phase-debt handoff order.
Call configure_overrides(configured_v7_pipeline) after normal configuration.
No original source file is edited. This does not change the key solver.
"""
from gauge_park_lender import GaugeLender as OriginalGaugeLender
from tower_inverse import phase_product,kernel

class NoLoanGaugeLender(OriginalGaugeLender):
    def alloc_qubits(self,count):
        return self.builder.alloc_qubits(count)

class NoOpGaugeCarrier:
    def __init__(self,builder,flag,other):
        assert isinstance(builder,NoLoanGaugeLender)
        assert flag==builder.wire and len(other)==12
        self.b=builder;self.flag=flag;self.other=other
        self.anchor=None;self.mask=None;self.parks=0;self.unparks=0
        self.parked_phase_payments=0;self.events=[]
    def assert_anchor(self,unit):
        assert self.anchor is not None and tuple(self.anchor)==tuple(unit)
    def park(self,unit,label=''):
        assert self.anchor is None and self.b.idle and not self.b.enabled
        self.anchor=unit;self.parks+=1;self.b.enabled=True
        self.events.append(('logical_park_no_quantum_action',label))
    def unpark(self,label=''):
        assert self.anchor is not None and self.b.idle and self.b.enabled
        self.b.enabled=False;self.anchor=None;self.unparks+=1
        self.events.append(('logical_unpark_no_quantum_action',label))
    def move(self,unit,label='',between=lambda:None):
        self.unpark(label);between();self.park(unit,label)
    def clean_boundary(self):
        assert self.anchor is None and self.mask is None and self.b.idle and not self.b.enabled

def ordinary_repay_parked_scale(builder,carrier,target,mask,label=''):
    assert builder is carrier.b and carrier.anchor is not None and builder.idle
    phase_product(builder,target,carrier.anchor,mask,kernel(12))
    builder.free(mask)
    carrier.parked_phase_payments+=1
    carrier.events.append(('ordinary_product_phase',label))

def configure_overrides(P):
    """Install exact no-loan providers, return a restoration receipt."""
    assert P.NewOuter is not None and P.NewWindow is not None
    import transpose_handoff_window
    changes=[];seen=set()
    def set_value(obj,name,value):
        key=(id(obj),name)
        if key in seen:return
        seen.add(key);changes.append((obj,name,getattr(obj,name)))
        setattr(obj,name,value)
    set_value(P.NewOuter,'GaugeLender',NoLoanGaugeLender)
    set_value(P.NewOuter,'GaugeCarrier',NoOpGaugeCarrier)
    set_value(P.NewWindow,'repay_parked_scale',ordinary_repay_parked_scale)
    if hasattr(P.NewWindow,'Prior') and hasattr(P.NewWindow.Prior,'repay_parked_scale'):
        set_value(P.NewWindow.Prior,'repay_parked_scale',ordinary_repay_parked_scale)
    set_value(transpose_handoff_window,'repay_parked_scale',ordinary_repay_parked_scale)
    return changes

def restore_overrides(receipt):
    for obj,name,value in reversed(receipt):setattr(obj,name,value)
