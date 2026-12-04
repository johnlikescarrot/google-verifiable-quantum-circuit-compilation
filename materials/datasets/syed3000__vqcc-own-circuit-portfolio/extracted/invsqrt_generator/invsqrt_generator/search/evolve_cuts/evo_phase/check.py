from patches import *
import check_nw,inspect
fn=inspect.getsource(check_nw.check).replace("(HERE/'model_nw.json')","(BASE/'model_nw.json')")
ctx=dict(check_nw.__dict__,BASE=BASE,HERE=HERE/sys.argv[1]);exec(compile(fn,str(Path(__file__)), 'exec'),ctx);ctx['check'](8192)
