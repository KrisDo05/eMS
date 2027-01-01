"""Bundled user guide, available offline with both packaged editions."""
from pathlib import Path
import hashlib

GUIDE_NAME = "eMS_User_Manual_R05.pdf"
GUIDES = {"ems": GUIDE_NAME, "emd": "eMD_User_Manual_R01.pdf"}

def bundled_guide(manual="ems"):
    return Path(__file__).resolve().parent/"docs"/GUIDES[manual]

def materialize_guide(directory=None,manual="ems"):
    """Make a persistent content-addressed copy; do not overwrite changed files."""
    import project_core
    source=bundled_guide(manual)
    data=source.read_bytes()
    if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
        raise ValueError("The bundled user guide is not a valid PDF.")
    digest=hashlib.sha256(data).hexdigest()
    base=Path(directory) if directory is not None else project_core.CONFIG.parent/".ems-guides"
    dest=base/digest[:16]/source.name
    dest.parent.mkdir(parents=True,exist_ok=True)
    try:
        with dest.open("xb") as f: f.write(data)
    except FileExistsError:
        pass
    if dest.read_bytes()!=data:
        raise ValueError("The saved guide is different from the bundled version. Keep it and choose another guide location.")
    return dest

def read_manuals():
    """Load the same structured source used to generate the bundled PDFs."""
    import json
    data = json.loads((Path(__file__).resolve().parent/"docs"/"user_guides.json").read_text(encoding="utf-8"))
    manuals = {item["name"].lower(): item for item in data}
    if set(manuals) != set(GUIDES) or any(not item["chapters"] for item in manuals.values()):
        raise ValueError("Could not load the bundled guide.")
    return manuals

def normalized(value):
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD",str(value).casefold().replace("đ","d")) if not unicodedata.combining(ch))

def matching_chapters(manual,query):
    words=normalized(query).split()
    matches=[]
    for i,ch in enumerate(manual["chapters"]):
        source=" ".join([ch["title"],ch["intro"],ch.get("note","")]+[s for section in ch["sections"] for s in [section["title"],*section["steps"]]])
        source=normalized(source)
        if all(word in source for word in words):matches.append(i)
    return matches
