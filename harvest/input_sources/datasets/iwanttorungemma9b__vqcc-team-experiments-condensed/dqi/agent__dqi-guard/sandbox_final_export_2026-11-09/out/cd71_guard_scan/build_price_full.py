import json, math, collections
from pathlib import Path
ROOT=Path('/home/user/work/out')
INV=json.load(open(ROOT/'guard_inventory_cd71c482.json'))
USES=json.load(open(ROOT/'guard_all_and_use_records_cd71c482.json')) if (ROOT/'guard_all_and_use_records_cd71c482.json').exists() else json.load(open(ROOT/'cd71-anduse-download/cd71-anduse-all-4192/code/out/guard_all_and_use_records.json'))
PROBE=json.load(open(ROOT/'guard_probe_all_cd71c482.json'))
OFF=json.load(open(ROOT/'cd71-official-probe-download/cd71-official-probe-512/code/out/target_guard_probe_official_512.json'))
POS=json.load(open(ROOT/'cd71-positive-probe-download/cd71-positive-probe-512/code/out/target_guard_probe_positive_512.json'))
POSFIX=json.load(open(ROOT/'cd71-positive-fixture-download/cd71-positive-fixture-probe-2/code/out/target_guard_probe_positive_fixtures.json'))
ALL4096=json.load(open(ROOT/'cd71-all-guards-official-4096-download/cd71-all-guards-official-4096/code/out/target_guard_probe_all_non_scan_official_4096.json'))
# Exact official verifier probabilities for the Hamming-weight law.
import sys
sys.path.insert(0,'/home/user/work/bundle/verifiers_small')
import dqi.verify_submission_dqi as V
wp=(V.optimal_dqi_weights(V.DEFAULT_M,V.DEFAULT_N//2,V.DEFAULT_DEGREE,V.DEFAULT_R)**2).tolist()
# Probe 96 complemented flags. Guard IDs are ordered by KMX measurement point.
comp_probe=PROBE['guards'][:96]
assert len(comp_probe)==96
# All-use rows are keyed by (section,start,end) and include 71 other positive AND motifs.
usemap={(r['section'],r['start'],r['end']):r for r in USES}
all_words=[(PROBE,w) for w in PROBE['words']]+[(OFF,w) for w in OFF['words']]+[(ALL4096,w) for w in ALL4096['words']]
def guard_word_ids(g,probe):
    return set(g['trigger_indices'])
comp_records=[]
for gi,g in enumerate(comp_probe):
    inv=next(r for r in INV if r['section']==g['section'] and r['start']==g['start'] and r['end']==g['end'])
    use=usemap[(g['section'],g['start'],g['end'])]['uses']
    by=collections.defaultdict(lambda:[0,0])
    low_hits=low_n=pole_hits=pole_n=0
    for d,w in all_words:
        if d is OFF:
            i=d['words'].index(w) if False else None
            # Iterate outside instead below.
            continue
    for d in (PROBE,OFF,ALL4096):
        pg=next(x for x in d['guards'] if x['section']==g['section'] and x['start']==g['start'] and x['end']==g['end'])
        hits=set(pg['trigger_indices'])
        for i,w in enumerate(d['words']):
            hit=i in hits
            if w['source']=='ordinary_control' or w['source']=='official_distribution':
                if w['weight']>=18:
                    by[w['weight']][0]+=int(hit);by[w['weight']][1]+=1
            elif w['source']=='lowweight_control':
                low_n+=1;low_hits+=int(hit)
            elif w['source']=='same_node_pole':
                pole_n+=1;pole_hits+=int(hit)
    per_weight={str(k):{'hits':h,'n':n,'rate':h/n} for k,(h,n) in sorted(by.items())}
    p_emp=sum(wp[k]*(h/n) for k,(h,n) in by.items() if n)
    unresolved=any(h not in (0,n) for h,n in by.values())
    # Use a uniform-field prior when no passing hit was observed; this is a proxy, not a proof.
    p_prior=2.0**(-g['n'])
    p_used=max(p_emp,p_prior)
    lam=p_used*102400
    penalty=1750*lam
    lower_saved=inv['T_compute']+use['CCX_control']+use['CSWAP_control']+use['CCZ']
    comp_records.append({
      'guard_id':gi,'section':g['section'],'kmx_lines':[g['start'],g['end']],
      'measurement_line':g['measurement_line'],'flag_qubit':g['flag_qubit'],'width':g['n'],
      'input_qubits':inv['inputs'],'exact_predicate':'all listed input bits are 0',
      'T_compute_including_measurement_uncompute':inv['T_compute'],
      'direct_uses':use,'gross_saved_T_ceiling_compute_plus_Toffoli_like_uses':lower_saved,
      'direct_CSWSwap_T_count_in_ceiling':use['CSWAP_control'],
      'activation_by_weight':per_weight,
      'p_passing_activation_empirical_weighted':p_emp,
      'p_uniform_field_proxy':p_prior,
      'p_used_for_conservative_price':p_used,
      'lambda_delta_upper_errors_per_run':lam,'price_upper_T':penalty,
      'net_saved_T_ceiling_minus_price':lower_saved-penalty,
      'sampled_all_weights_deterministic':not unresolved,
      'already_failing_overlap_fixture':{'lowweight_hits':low_hits,'lowweight_n':low_n,'pole_hits':pole_hits,'pole_n':pole_n,
          'pole_nodes':g.get('trigger_pole_nodes',{})},
      'already_fails_without_guard':'no—passing activation observed' if p_emp>0 else 'unknown—no passing activation sampled; existing-failure overlap is not a proof',
      'price_status':'fixture-supported weight map' if not unresolved and p_emp>0 else 'uniform-field proxy; no passing hit in sample' if p_emp==0 else 'partial empirical rate; uncertainty high'
    })
# Positive AND motifs: not complemented, so predicate is conjunction of all listed input bits = 1.
pos_records=[]
for gi,g in enumerate(POS['guards']):
    inv=next(r for r in INV if r['section']==g['section'] and r['start']==g['start'] and r['end']==g['end'])
    use=usemap[(g['section'],g['start'],g['end'])]['uses']
    gp=next(x for x in POSFIX['guards'] if x['section']==g['section'] and x['start']==g['start'] and x['end']==g['end'])
    by=collections.defaultdict(lambda:[0,0])
    for d,pg in [(POS,g),(POSFIX,gp),(ALL4096,next(x for x in ALL4096['guards'] if x['section']==g['section'] and x['start']==g['start'] and x['end']==g['end']))]:
        hits=set(pg['trigger_indices'])
        for i,w in enumerate(d['words']):
            if (w['source']=='official_distribution' or w['source']=='ordinary_control') and w['weight']>=18:
                by[w['weight']][0]+=int(i in hits);by[w['weight']][1]+=1
    per_weight={str(k):{'hits':h,'n':n,'rate':h/n} for k,(h,n) in sorted(by.items())}
    p_emp=sum(wp[k]*(h/n) for k,(h,n) in by.items() if n)
    prior=2**(-g['n']);pused=max(p_emp,prior)
    lower=inv['T_compute']+use['CCX_control']+use['CSWAP_control']+use['CCZ'];penalty=1750*pused*102400
    pos_records.append({'guard_id':gi,'section':g['section'],'kmx_lines':[g['start'],g['end']],
      'flag_qubit':g['flag_qubit'],'width':g['n'],'input_qubits':inv['inputs'],
      'exact_predicate':'all listed input bits are 1','T_compute_including_measurement_uncompute':inv['T_compute'],
      'direct_uses':use,'gross_saved_T_ceiling_compute_plus_Toffoli_like_uses':lower,
      'already_fails_without_guard':'no—passing activation observed' if p_emp>0 else 'unknown—no passing activation sampled; existing-failure overlap is not a proof',
      'activation_by_weight':per_weight,'p_passing_activation_empirical_weighted':p_emp,
      'p_uniform_field_proxy':prior,'p_used_for_conservative_price':pused,
      'lambda_delta_upper_errors_per_run':pused*102400,'price_upper_T':penalty,
      'net_saved_T_ceiling_minus_price':lower-penalty,
      'fixture_overlap':{'official512_hits':g['trigger_count'],'official4096_hits':next(x for x in ALL4096['guards'] if x['section']==g['section'] and x['start']==g['start'] and x['end']==g['end'])['trigger_count'],'lowweight_hits':gp['trigger_sources'].get('lowweight_control',0),
        'pole_hits':gp['trigger_sources'].get('same_node_pole',0),'pole_nodes':gp.get('trigger_pole_nodes',{}),
        'ordinary_control_hits':gp['trigger_sources'].get('ordinary_control',0)},
      'price_status':'fixture-supported weighted rate' if p_emp>0 else 'uniform-field proxy; no passing hit in sample'})
# Individual scan checks. The exact target count and 12-CZ use motif match the
# source Chien loop that skips j=0..69 and visits j=70..4094.
scan_inv=sorted([r for r in INV if r['section']=='scan'],key=lambda r:r['start'])
scan_records=[]
for point,r in enumerate(scan_inv,start=70):
    u=usemap[('scan',r['start'],r['end'])]['uses']
    scan_records.append({'section':'scan','kmx_lines':[r['start'],r['end']],
      'point_index_inferred_from_sequential_scan':point,'width':r['n'],'input_qubits':r['inputs'],
      'predicate':'locator B(alpha^point)=0 and the projected 12-bit mask at this point is nonzero',
      'T_compute_including_measurement_uncompute':r['T_compute'],
      'direct_uses':u,'already_fails_without_guard':'no—root correction is needed on valid errors',
      'p_trigger_CF_model':sum(k*p for k,p in enumerate(wp))/4096,
      'p_already_failing':0.0,'p_new_error_upper_bound':sum(k*p for k,p in enumerate(wp))/4096,
      'lambda_delta_upper_errors_per_run':sum(k*p for k,p in enumerate(wp))/4096*102400,
      'price_upper_T':1750*sum(k*p for k,p in enumerate(wp))/4096*102400,
      'gross_saved_T_ceiling':r['T_compute']+u['CCX_control']+u['CSWAP_control']+u['CCZ'],
      'net_saved_T_ceiling_minus_price':r['T_compute']+u['CCX_control']+u['CSWAP_control']+u['CCZ']-1750*sum(k*p for k,p in enumerate(wp))/4096*102400})
# Scan family aggregate. Per-position check requires both a root and nonzero projected mask.
mean_w=sum(k*p for k,p in enumerate(wp))
p_scan=mean_w/4096
scan={'count':4025,'width':12,'T_compute_per_guard':11,'direct_phase_uses_CZ_per_guard':12,
      'predicate':'locator B(beta_j)=0 and projected mask M_j != 0, for one scanned point j',
      'per_shot_probability_root_and_active_mask':p_scan,
      'root_probability_without_mask_gate':mean_w/4095,
      'expected_weight':mean_w,'lambda_delta_upper_per_guard_errors_per_run':p_scan*102400,
      'price_upper_T_per_guard':1750*p_scan*102400,
      'gross_saved_T_per_guard':11,'net_saved_T_upper_bound_per_guard':11-1750*p_scan*102400,
      'note':'error probability can be lower by phase parity; this prices every activated root as harmful, a conservative upper bound.'}
result={'target_sha256':'cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671',
 'scoring':{'shots_per_run':102400,'T_per_delta_lambda':1750},
 'official_weight_probabilities':{str(k):p for k,p in enumerate(wp)},
 'method':'Per-weight trigger fractions from 512+4,096 official-distribution shots plus two generated ordinary controls at each weight 18..35. Uniform-field proxy is used where no passing activation was observed. Prices conservatively assume any newly exposed passing activation becomes an error; this is not a measured candidate delta.',
 'complemented_zero_guards':comp_records,'scan_root_checks':scan,'uncomplemented_and_motifs':pos_records,'scan_checks':scan_records,
 'cfmodel_official_4096':json.load(open(ROOT/'cf_guard_sample_4096.json')),'probe_fixtures':{'official_distribution_512':OFF['source_totals'],'official_distribution_4096':ALL4096['source_totals'],'positive_and_official_distribution_512':POS['source_totals'],
   'pole_lowweight_controls':{'n':len(PROBE['words']),'same_node_poles':sum(w['source']=='same_node_pole' for w in PROBE['words']),
     'lowweight':sum(w['source']=='lowweight_control' for w in PROBE['words'])}}}
(ROOT/'guard_price_full_cd71c482.json').write_text(json.dumps(result,indent=2)+'\n')
print('meanW',mean_w,'scan p',p_scan,'scan penalty',scan['price_upper_T_per_guard'])
print('Top 15 by net lower',[(r['guard_id'],r['section'],r['kmx_lines'][0],round(r['gross_saved_T_ceiling_compute_plus_Toffoli_like_uses'],2),round(r['price_upper_T'],2),round(r['net_saved_T_ceiling_minus_price'],2),r['price_status']) for r in sorted(comp_records,key=lambda x:x['net_saved_T_ceiling_minus_price'],reverse=True)[:15]])
print('positive AND top',[(r['guard_id'],r['section'],r['kmx_lines'][0],r['width'],round(r['p_passing_activation_empirical_weighted'],4),round(r['gross_saved_T_ceiling_compute_plus_Toffoli_like_uses'],2),round(r['net_saved_T_ceiling_minus_price'],2)) for r in sorted(pos_records,key=lambda x:x['net_saved_T_ceiling_minus_price'],reverse=True)[:10]])
