"""Bundled user guide, available offline with both packaged editions."""
from pathlib import Path
import hashlib

GUIDE_NAME = "eMS_Global_Customer_Master_Huong_dan_R02.pdf"

def bundled_guide():
    return Path(__file__).resolve().parent/"docs"/GUIDE_NAME

def materialize_guide(directory=None):
    """Make a persistent content-addressed copy; do not overwrite changed files."""
    import project_core
    source=bundled_guide()
    data=source.read_bytes()
    if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
        raise ValueError("The bundled user guide is not a valid PDF.")
    digest=hashlib.sha256(data).hexdigest()
    base=Path(directory) if directory is not None else project_core.CONFIG.parent/".ems-guides"
    dest=base/digest[:16]/GUIDE_NAME
    dest.parent.mkdir(parents=True,exist_ok=True)
    try:
        with dest.open("xb") as f: f.write(data)
    except FileExistsError:
        pass
    if dest.read_bytes()!=data:
        raise ValueError("The saved guide is different from the bundled version. Keep it and choose another guide location.")
    return dest
