import json, glob, sys
W = []
for f in sorted(glob.glob('/workspaces/dfthc_work/lead2/dqi_fail/poles/gen_*.json')):
    W += json.load(open(f))['words']
for w in W: w['tag'] = f"pole{w['pole_node']}"
json.dump(dict(words=W), open('/workspaces/dfthc_work/lead2/dqi_fail/poles/all_poles.json', 'w'))
print(len(W), sorted(w['pole_node'] for w in W))
