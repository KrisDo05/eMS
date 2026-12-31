"""Read-only Plant layout file references stored in the customer master database."""
from pathlib import Path, PurePosixPath, PureWindowsPath
import sqlite3

FORMATS=(".pdf",".dxf",".dwg")
LAYOUT_SHEET="09_Plant_Layouts"
LAYOUT_HEADERS=("Location Reference","Layout Name","Revision","Path Type","Linked Path","Current")


def ensure_layout_schema(c):
    c.execute("""CREATE TABLE IF NOT EXISTS plant_layouts(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      plant_id INTEGER NOT NULL REFERENCES master_nodes(id) ON DELETE RESTRICT,
      name TEXT NOT NULL, revision TEXT NOT NULL,
      path_type TEXT NOT NULL CHECK(path_type IN ('relative','absolute')),
      path TEXT NOT NULL, path_key TEXT NOT NULL,
      is_current INTEGER NOT NULL DEFAULT 0 CHECK(is_current IN (0,1)),
      UNIQUE(plant_id,path_type,path_key))""")
    c.execute("""CREATE UNIQUE INDEX IF NOT EXISTS plant_layout_current
                 ON plant_layouts(plant_id) WHERE is_current=1""")


def _field(value,limit=250):
    value=str(value if value is not None else "").strip()
    if len(value)>limit or any(ord(ch)<32 for ch in value):
        raise ValueError("Layout fields must be single-line text.")
    return value


def _plant(c,plant_id):
    row=c.execute("SELECT level FROM master_nodes WHERE id=?",(plant_id,)).fetchone()
    if row is None or row[0]!=2:
        raise ValueError("Select a Plant to manage its layouts.")


def normalize_reference(kind,path):
    kind=_field(kind,16).lower()
    path=_field(path,4096)
    if not path or kind not in ("relative","absolute"):
        raise ValueError("Invalid layout file reference.")
    if kind=="relative":
        p=PurePosixPath(path.replace("\\","/"))
        if p.is_absolute() or ".." in p.parts or not p.parts or ":" in path:
            raise ValueError("Invalid layout file reference.")
        path=p.as_posix()
    elif not (Path(path).is_absolute() or PureWindowsPath(path).is_absolute()):
        raise ValueError("Invalid layout file reference.")
    if Path(path.replace("\\","/")).suffix.lower() not in FORMATS:
        raise ValueError("Select a PDF, DXF or DWG file.")
    return kind,path,path.replace("\\","/").casefold()


def make_reference(path,root=None):
    candidate=Path(path).expanduser().resolve(strict=True)
    if not candidate.is_file():
        raise ValueError("Layout file is not available. Relink the file.")
    if root is not None:
        try:
            relative=candidate.relative_to(Path(root).resolve(strict=True))
            return normalize_reference("relative",relative.as_posix())
        except (ValueError,OSError):
            pass
    return normalize_reference("absolute",str(candidate))


def resolve_reference(record,root=None):
    kind,path,_=normalize_reference(record["path_type"],record["path"])
    if kind=="relative":
        if root is None or not Path(root).is_absolute():return None
        return Path(root).joinpath(*PurePosixPath(path).parts)
    return Path(path) if Path(path).is_absolute() else None


def _values(name,revision,path_type,path):
    name=_field(name);revision=_field(revision,80)
    if not name:raise ValueError("Enter a layout name.")
    return (name,revision,*normalize_reference(path_type,path))


def insert_reference(c,plant_id,name,revision,path_type,path,current=False,merge=False):
    """Insert validated metadata only; optionally merge exact workbook rows."""
    _plant(c,plant_id)
    vals=_values(name,revision,path_type,path)
    existing=c.execute("SELECT * FROM plant_layouts WHERE plant_id=? AND path_type=? AND path_key=?",
                       (plant_id,vals[2],vals[4])).fetchone()
    if existing:
        if merge and (existing["name"],existing["revision"],existing["path_type"],existing["path"],existing["path_key"],bool(existing["is_current"]))==(*vals,bool(current)):
            return existing["id"],False
        raise ValueError("This layout file is already linked to the Plant.")
    if current and c.execute("SELECT 1 FROM plant_layouts WHERE plant_id=? AND is_current=1",(plant_id,)).fetchone():
        raise ValueError("This Plant already has a current layout. Nothing was changed.")
    r=c.execute("INSERT INTO plant_layouts(plant_id,name,revision,path_type,path,path_key,is_current) VALUES(?,?,?,?,?,?,?)",
                (plant_id,*vals,int(bool(current))))
    return r.lastrowid,True


class PlantLayouts:
    def __init__(self,database):
        self.db=database

    def list(self,plant_id=None):
        with self.db.connection() as c:
            if plant_id is not None:
                _plant(c,plant_id)
                rows=c.execute("SELECT * FROM plant_layouts WHERE plant_id=? ORDER BY is_current DESC,id DESC",(plant_id,))
            else:
                rows=c.execute("SELECT * FROM plant_layouts ORDER BY plant_id,is_current DESC,id DESC")
            return [dict(r) for r in rows]

    def add(self,plant_id,name,revision,path,root=None):
        kind,stored,key=make_reference(path,root)
        with self.db.connection() as c:
            _plant(c,plant_id)
            first=not c.execute("SELECT 1 FROM plant_layouts WHERE plant_id=?",(plant_id,)).fetchone()
            return insert_reference(c,plant_id,name,revision,kind,stored,current=first)[0]

    @staticmethod
    def _assert_current(c,expected):
        row=c.execute("SELECT * FROM plant_layouts WHERE id=?",(expected["id"],)).fetchone()
        if row is None or dict(row)!=expected:
            raise ValueError("Layout record changed. Refresh first.")
        _plant(c,expected["plant_id"])

    def edit(self,expected,name,revision,new_path=None,root=None):
        if new_path is None:
            kind,stored=expected["path_type"],expected["path"]
        else:
            kind,stored,key=make_reference(new_path,root)
        vals=_values(name,revision,kind,stored)
        with self.db.connection() as c:
            self._assert_current(c,expected)
            try:
                c.execute("UPDATE plant_layouts SET name=?,revision=?,path_type=?,path=?,path_key=? WHERE id=?",(*vals,expected["id"]))
            except sqlite3.IntegrityError:
                raise ValueError("This layout file is already linked to the Plant.") from None

    def set_current(self,expected):
        with self.db.connection() as c:
            self._assert_current(c,expected)
            c.execute("UPDATE plant_layouts SET is_current=0 WHERE plant_id=?",(expected["plant_id"],))
            c.execute("UPDATE plant_layouts SET is_current=1 WHERE id=?",(expected["id"],))

    def remove(self,expected):
        # Only the metadata link is removed. The source file is never touched.
        with self.db.connection() as c:
            self._assert_current(c,expected)
            c.execute("DELETE FROM plant_layouts WHERE id=?",(expected["id"],))
