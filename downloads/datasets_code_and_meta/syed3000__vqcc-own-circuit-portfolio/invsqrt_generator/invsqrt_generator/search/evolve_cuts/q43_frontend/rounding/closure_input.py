from helper_table import *
z=json.loads((P/'exchange_distance.json').read_text())['support_groups']
for row in block:print(*row)
rows=[i for i,*_ in block]
for s in z:print(sum(1<<rows.index(i) for i in s))
