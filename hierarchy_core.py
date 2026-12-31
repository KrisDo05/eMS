"""Explicit recovery of factories entered in place of plants."""
from contextlib import closing
import sqlite3
from uuid import uuid4
from customer_master import ancestry

def plan_reclassify(nodes, target_id, source_ids):
    """Return affected records with new levels/parents, without modifying input."""
    lookup={n["id"]:n for n in nodes}
    target=lookup.get(target_id); sources=list(dict.fromkeys(source_ids))
    if not target or target["level"]!=1 or not sources or target_id in sources:
        raise ValueError("Select a destination factory and at least one other factory to convert.")
    source_set=set(sources)
    for id in sources:
        n=lookup.get(id)
        if not n or n["level"]!=1 or n["parent"]!=target["parent"]:
            raise ValueError("Only factories under the same customer can be converted to plants.")
    existing={n["code_key"] for n in nodes if n["parent"]==target_id}
    if any(lookup[id]["code_key"] in existing for id in sources):
        raise ValueError("Destination already contains a plant with the same code. Nothing was changed.")
    affected=[]
    for n in nodes:
        if any(a["id"] in source_set for a in ancestry(nodes,n["id"])):
            if n["level"]>=5:
                raise ValueError("A branch already contains a Station; moving it would exceed the hierarchy. Nothing was changed.")
            affected.append((n["id"],target_id if n["id"] in source_set else n["parent"],n["level"]+1))
    return affected

def reclassify_factories(db, expected_nodes, target_id, source_ids):
    """Atomic move, preserving IDs, all attributes and descendant relations.
    Historical project snapshots are deliberately untouched.
    """
    source_ids=list(source_ids)
    backup=None
    try:
        with db.connection() as c:
            nodes=[dict(r) for r in c.execute("SELECT * FROM master_nodes ORDER BY level,code_key,id")]
            if nodes!=expected_nodes:
                raise ValueError("Master record changed. Refresh first.")
            changes=plan_reclassify(nodes,target_id,source_ids)
            for nid,parent,level in changes:
                if level!=2 and c.execute("SELECT 1 FROM plant_layouts WHERE plant_id=?",(nid,)).fetchone():
                    raise ValueError("Remove Plant layout links before converting a Plant to another level.")
            # Snapshot the committed DB using SQLite's online backup API before any modifications.
            backup=db.path.with_name(db.path.stem+".before-reclassify-"+uuid4().hex+".sqlite3")
            with closing(sqlite3.connect(db.path)) as original, closing(sqlite3.connect(backup)) as copy:
                original.backup(copy)
            for id,parent,level in changes:
                c.execute("UPDATE master_nodes SET parent=?,level=? WHERE id=?",(parent,level,id))
        return len(changes),backup
    except BaseException:
        # A completed backup is intentionally retained even if a later transaction fails.
        raise
