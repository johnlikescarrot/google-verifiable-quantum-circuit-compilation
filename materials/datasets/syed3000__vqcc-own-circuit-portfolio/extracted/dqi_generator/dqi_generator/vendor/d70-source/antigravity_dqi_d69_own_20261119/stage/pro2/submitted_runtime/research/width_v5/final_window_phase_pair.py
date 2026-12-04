# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Replace two closing window inverses used only for phase repayment.

The actual third steps n12 and n15 have no remaining source consumer at
this tail. Their raw map multiplies the two RHS heads by beta. The existing
paired quotient phase pays both old-head masks and the exact incoming
inverse-beta mask, so no quantum reciprocal is created here.

This is a standalone production-V5 optimization. It requires none of the
selective width wrappers or cross-pass source-return retimings.
"""
import transpose14_core as C
import transpose14_window as W
from monic_forney import evaluate_low,high_terms,add_scaled,F,flat
from tower_inverse import apply_inplace_linear

ORIGINAL_EMIT=W.emit
TRANSPOSE_WINDOWS=W.TRANSPOSE_WINDOWS
CALLS=[]


def finish_pair(step):
    assert step.closing and step.n in (12,15) and step.debt is not None
    assert step.flag is not None and step.flagmask is None
    # The old border has partial=0, hence no arithmetic. Both masks are
    # ordinary polynomial head masks; step.debt is exactly the tower-basis
    # inverse mask expected by the production paired62 provider.
    C.paired_scale.multiply_closing(step.b,step.heads,step.B[-1],step.debt)
    step.debt=None
    step.route(False)
    C.erase_zero(step.b,step.B[-1],step.flag)
    step.b.free(step.flag);step.flag=None
    CALLS.append(dict(n=step.n,closing=True,old_static_T=176,new_static_T=173,static_saving_T=3))

def _emit_closing(builder,A,B,rhss,inverse,previous,context,closing):
    n=len(B);assert n>=4 and context is not None
    m=n-3;steps=[];a=A;b=B;rs=rhss;prior=previous
    fuse_upper=n in TRANSPOSE_WINDOWS
    def low_basis(reverse=False,transpose=False):
        for rhs in rhss:
            if transpose:apply_inplace_linear(builder,flat(rhs[:m]),C.virtual.dual_evaluation_rows(m,reverse))
            else:evaluate_low(builder,rhs[:m],reverse)
    def overflow(transpose=False):
        for rhs in rhss:
            if transpose:
                for point,value in enumerate(rhs[:m]):
                    for degree,target in enumerate(rhs[m:],m):add_scaled(builder,value,target,F.pow(point,degree))
            else:high_terms(builder,rhs[:m],list(enumerate(rhs[m:],m)))
    if inverse or fuse_upper:low_basis(transpose=not inverse);overflow(transpose=not inverse)
    for j in range(3):
        step=W.Step(builder,a,b,rs,prior,context,closing);steps.append(step)
        reciprocal=step.header(inverse,2-j if inverse or fuse_upper else None)
        if (inverse or fuse_upper) and j==2:
            step.merge('debt',C.erase_inverse_word(builder,step.B[-1],reciprocal,True))
            step.route(False)
            if inverse:
                # The physical third source witness is already queried.
                # Keep its quantum flag through the forward tensor; that
                # tensor does not release or return a mask for this bit.
                assert tuple(step.B[-1]) == tuple(B[n-3])
                W.tensor.emit(builder,A[:n-1],B[:n-2],B[n-2],B[n-1],rhss,
                            lambda slot,mask:steps[slot].merge('flagmask',mask),step.flag)
                low_basis(True,False)
                # Exactly source_only(), with its duplicate query removed.
                # No extra bit survives into the old source arithmetic.
                step.route(True)
                step.source(C.compact_inverse_twelve(builder,step.B[-1]))
            else:
                step.release()
                handoff=W.transpose_tensor.emit(builder,A[:n-1],B[:n-2],B[n-2],B[n-1],rhss,
                            lambda slot,mask:steps[slot].merge('flagmask',mask))
                step.adopt(handoff)
                low_basis(True,True)
                # Exactly source_only(), with its duplicate query removed.
                step.route(True)
                step.source(C.compact_inverse_twelve(builder,step.B[-1]))
        else:step.source(reciprocal)
        a,b,rs,prior=step.B,step.low,[r[:-1] for r in rs],step.quotient
    if inverse:
        for step in steps:
            if n==17 and step.n==17:
                context.gauge_carrier.unpark('top17 and16 prefix locals')
            step.local(True)
            if n==17 and step.n==16:
                context.gauge_carrier.park(A[-1], 'park during lower recursion')
    C.frame(builder,a,b,rs,False,inverse,prior,context,closing)
    if not inverse:
        for step in reversed(steps):
            if n==17 and step.n==16:
                context.gauge_carrier.unpark('top16 and17 closing locals')
            step.local(False)
            if n==17 and step.n==17:
                context.gauge_carrier.park(A[-1], 'park through source restoration')
    if not inverse or fuse_upper:
        step=steps[2];reciprocal=step.undo_source()
        step.merge('debt',C.erase_inverse_word(builder,step.B[-1],reciprocal,True))
        step.route(False)
        if not inverse:
            assert tuple(step.B[-1]) == tuple(B[n-3])
            # undo_source().query(pay=True) already retired every old mask
            # for this witness. No new third mask is created in the tensor.
            assert step.flagmask is None and step.n not in context.local_flags
            low_basis(transpose=False)
            W.tensor.emit(builder,A[:n-1],B[:n-2],B[n-2],B[n-1],rhss,
                        lambda slot,mask:steps[slot].merge('flagmask',mask),step.flag)
            assert step.flagmask is None and step.n not in context.local_flags
        else:
            step.release()
            low_basis(transpose=True)
            handoff=W.transpose_tensor.emit(builder,A[:n-1],B[:n-2],B[n-2],B[n-1],rhss,
                        lambda slot,mask:steps[slot].merge('flagmask',mask))
            step.adopt(handoff,pay=True)
        step.route(True)
        assert closing and not inverse and step.n in (12,15)
        finish_pair(step)
        for j in (1,0):
            step=steps[j];step.finish(step.undo_source(2-j,not inverse),inverse,2-j)
        overflow(transpose=inverse);low_basis(True,inverse)
    else:
        for step in reversed(steps):step.finish(step.undo_source(),True,None)
    assert all(s.flag is None and s.flagmask is None and s.debt is None for s in steps)


def emit(builder,A,B,rhss,inverse,previous,context,closing):
    if closing and not inverse and len(B) in (14,17):
        return _emit_closing(builder,A,B,rhss,inverse,previous,context,closing)
    return ORIGINAL_EMIT(builder,A,B,rhss,inverse,previous,context,closing)


def install():
    assert W.emit is ORIGINAL_EMIT or W.emit is emit
    W.emit=emit
    return CALLS
