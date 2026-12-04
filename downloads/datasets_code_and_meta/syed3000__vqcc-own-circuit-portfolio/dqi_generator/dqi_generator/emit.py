"""Rebase only the upstream I/O and installed-engine import onto this project."""
import argparse, importlib.abc, importlib.util, os, sys, types, atexit, json
from pathlib import Path

parser=argparse.ArgumentParser();parser.add_argument('--tree',required=True,type=Path);parser.add_argument('--raw',required=True,type=Path);parser.add_argument('--receipt',required=True,type=Path);parser.add_argument('--variant',choices=['v2','v3','defer','head','plain'],default='v2');args=parser.parse_args()
root=args.tree.resolve();d69=root/'antigravity_dqi_d69_own_20261119';lane=root/'dqi_laneB_middle_arch/src';builder=lane/'d70_laneB_builder.py'
sys.path.extend(json.loads(os.environ.get('DQI_HOST_PATHS', '[]')))
engine=importlib.util.find_spec('kickmix');assert engine and engine.origin
class InstalledFinder(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path,target=None):
  return importlib.util.spec_from_file_location('kickmix',engine.origin) if fullname=='kickmix' else None
m=types.ModuleType('mac_run');m.DarwinKickmixFinder=InstalledFinder;sys.modules['mac_run']=m
source=builder.read_text().replace('Path("/Users/asad.ali/Quantum-Kaggle/research/antigravity_dqi_d69_own_20261119")',repr(d69).replace('PosixPath(','Path(')).replace('D69_WS / "results" / "d69_elliptic_remaining.json"','D69_WS / "results_receipts" / "d69_elliptic_remaining.json"')
parts='61A,62A,62B,62C,63A,65A,66A,66B,67A,67B,68A,68B,P4B,P4O,P4P,P4R,P4S,P4V,P4AD,P4AE,P4AI,P4BL,P4BM,P4BN,69H,69I,ALL183,70B1,70B2,70B3,70B4,70B5,70B6'
if args.variant=='v3':parts+=',70B7,70A'
sys.argv=[str(builder),'--parts',parts,'--out',str(args.raw.resolve()),'--receipt',str(args.receipt.resolve())]
static_counts = {'v2': 359597, 'defer': 359471, 'head': 359391, 'plain': 359293}
if args.variant in static_counts:
 sys.argv += ['--expected-raw-T', str(static_counts[args.variant])]
if args.variant in ('defer', 'head', 'plain'):
 sys.path.insert(0, str(Path(__file__).resolve().parent))
 anchor = '        import d70_laneB_upgrades as D70\n'
 assert source.count(anchor) == 1
 extension = ''
 if args.variant == 'head':
  extension += '        from inplace_head import install as _install_head\n        _install_head(D70)\n'
 if args.variant == 'plain':
  extension += '        from retained_head import install as _install_head\n        _install_head(D70)\n        from retained_head import install_deferred as _install_debt\n        env._new_bulk_debt = _install_debt(D70)\n'
 else:
  extension += '        from deferred_bulk import install as _install_debt\n        env._new_bulk_debt = _install_debt(D70)\n'
 source = source.replace(anchor, anchor + extension)
if args.variant == 'plain':
 marker='        with ctx_183 as c183, ctx_70b1, ctx_70b2, ctx_70b6, ctx_70a, ctx_70b7:\n'
 assert source.count(marker)==1
 source=source.replace(marker,marker+'            from plain_pairs import install as _install_pairs\n            _install_pairs(D70,[])\n')
def protection(event,params):
 if event=='open' and isinstance(params[0],(bytes,str)):
  label=os.fsdecode(params[0])
  if '/Users/asad.ali/Quantum-Kaggle' in label:raise PermissionError('outside-project path reached')
sys.addaudithook(protection)
exec(compile(source,str(builder),'exec'),dict(__file__=str(builder),__name__='__main__'))
