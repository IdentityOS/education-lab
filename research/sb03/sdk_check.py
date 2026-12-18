"""Independent check for SB03, run from the repository root."""
import inspect
from pathlib import Path
import subprocess
from workbench.native import require_native_backend, PINNED_SDK_COMMIT

def verified_backend():
    backend,_=require_native_backend()
    source=Path(inspect.getfile(backend)).resolve()
    root=source.parents[1]
    def git(*args):
        return subprocess.check_output(['git','-C',str(root),*args]).strip()
    if git('rev-parse','HEAD').decode()!=PINNED_SDK_COMMIT:
        raise ValueError('Imported IdentityOS SDK revision mismatch')
    if source!=root/'runtime'/'persistence.py':
        raise ValueError('Unexpected SDK origin')
    if git('status','--porcelain','--','runtime') or git('show','HEAD:runtime/persistence.py')!=source.read_bytes().strip():
        raise ValueError('Uncommitted runtime changes')
    return backend
