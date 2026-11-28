"""Shared ST01 machinery: loads q11 -> q14 (buyer fix) -> q16 definitions without running their prints.
Run from the dataset folder (cwd must contain data/notices.parquet)."""
import os, io, contextlib
_d=os.path.dirname(os.path.abspath(__file__))
def _src(f,cut=None):
    s=open(os.path.join(_d,f)).read()
    return s.split(cut)[0] if cut else s
# q16 execs q15 -> q14 -> q11 via __file__ paths; provide __file__ and silence prints
_g={'__file__':os.path.join(_d,'q16.py')}
with contextlib.redirect_stdout(io.StringIO()):
    exec(_src('q16.py',"base=[x for x"),_g)
globals().update({k:v for k,v in _g.items() if not k.startswith('__')})
