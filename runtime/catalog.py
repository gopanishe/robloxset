"""Private, local asset index. Never copy the asset pack into the project."""

import csv
import html
import json
import sqlite3
from contextlib import closing


def index(folder, version):
    db = folder.parent / "catalog.db"
    manifests = sorted((folder.parent / "AssetPacks").glob("*/index.json"))
    files = sorted(folder.rglob("CATALOG.csv"))
    version += repr([(str(p), p.stat().st_mtime_ns, p.stat().st_size)
                     for p in files + manifests])
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS metadata (version TEXT)")
        if conn.execute(
            "SELECT 1 FROM metadata WHERE version=?", (version,)
        ).fetchone():
            return db
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("DELETE FROM metadata")
        conn.execute("DROP TABLE IF EXISTS resources")
        conn.execute(
            "CREATE TABLE resources (category TEXT, label TEXT, terms TEXT, data TEXT)"
        )
        for file in files:
            category = file.relative_to(folder).parts[0]
            with file.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream):
                    label = next(
                        (
                            row.get(k)
                            for k in ("asset", "id", "clip", "name", "preset", "path")
                            if row.get(k)
                        ),
                        category,
                    )
                    terms = " ".join([category, *map(str, row.values())]).casefold()
                    conn.execute(
                        "INSERT INTO resources VALUES (?,?,?,?)",
                        (category, label, terms, json.dumps(row, ensure_ascii=False)),
                    )
        for manifest in manifests:
            for category, label, row in json.loads(manifest.read_text(encoding="utf-8")):
                terms = " ".join([category, label, row["tags"]]).casefold()
                conn.execute("INSERT INTO resources VALUES (?,?,?,?)",
                             (category, label, terms, json.dumps(row, ensure_ascii=False)))
        counts = conn.execute(
            "SELECT category,count(*) FROM resources GROUP BY category"
        ).fetchall()
        if not counts:
            raise ValueError("No catalogues")

        conn.execute("INSERT INTO metadata VALUES (?)", (version,))
    return db


def query(db, words, limit):
    conditions = ["instr(terms,?) > 0" for _ in words]
    sql = "SELECT category,label,data FROM resources WHERE " + (
        " AND ".join(conditions) or "1"
    )
    with closing(sqlite3.connect(db)) as conn, conn:
        for category, label, data in conn.execute(
            sql + " ORDER BY category,label LIMIT ?",
            [w.casefold() for w in words] + [limit],
        ):
            yield category, label, json.loads(data)


def gallery(folder, db):
    path = folder.parent / "gallery.html"
    esc = html.escape
    temp = path.with_suffix(".html.tmp")
    with temp.open("w", encoding="utf-8") as out:
        out.write("""<!doctype html><html lang="ru"><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Robloxset · Библиотека</title>
<style>
*{box-sizing:border-box}body{background:#10141b;color:#eff4fa;font:15px system-ui;margin:0 4vw 4vw}
header{position:sticky;top:0;background:#10141b;padding:16px 0;z-index:1}
h2{margin:0 0 12px}span{color:#79e3bc;font-size:16px}
nav{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
input,select{background:#222d3a;color:inherit;padding:10px;border:1px solid #394658;border-radius:8px}
input[type=search]{flex:1;min-width:180px}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
article{background:#1b2430;border-radius:12px;padding:14px;overflow-wrap:anywhere}
img{width:100%;height:166px;object-fit:contain;display:block;margin:10px 0;background:#293442;border-radius:8px}
a{color:#83e5c4}small{color:#aec2da}audio{width:100%;margin:12px 0}h3{font-size:15px;user-select:all}
</style><header><h2>Robloxset　<span id="total"></span></h2><nav>
<input id="search" type=search placeholder="Поиск по названию и тегам">
<select id="pack"><option value="">Все наборы</option></select>
<select id="cat"><option value="">Все категории</option></select>""")
        out.write("</nav></header><main>")
        for cat, label, row in query(db, [], -1):
            pack = row.get("pack","LihFolk")
            terms = esc(" ".join([cat,label,*map(str,row.values())]).lower())
            out.write(f'<article data-q="{terms}" data-cat="{esc(cat)}" data-pack="{esc(pack)}"><small>{esc(pack)} · {esc(cat)}</small>')
            if cat in ("Materials", "Skies"):
                row["preview"] = row["path"] + "/preview.jpg"
            root = folder.parent / "AssetPacks" if row.get("pack") else folder
            for key in ("strip", "preview", "path", "rbxmx", "turntable"):
                if not row.get(key):
                    continue
                target = (folder / row[key]).resolve()
                if not target.is_relative_to(root.resolve()) or not target.exists():
                    continue
                url = esc(target.as_uri())
                if target.suffix.lower() in (".png",".jpg",".jpeg",".webp",".svg"):
                    out.write(f'<a href="{url}"><img loading="lazy" src="{url}" alt=""></a>')
                elif cat=="Audio":
                    out.write(f'<audio controls preload="none" src="{url}"></audio><a href="{url}">Файл</a>')
                else:
                    out.write(f'<a href="{url}">{esc(target.suffix.upper()[1:] or key)}</a> ')
            out.write(f'<h3>{esc(label)}</h3>')
            if row.get("geometry_preview"):
                out.write("<small>Геометрия без текстур</small><br>")
            out.write(esc(str(row.get("dims_studs") or row.get("size_units") or "")))
            if row.get("tris"):
                out.write(" · "+esc(str(row["tris"]))+" тр.")
            out.write("</article>")
        out.write(r"""</main><script>
const cards=[...document.querySelectorAll('article')], el=id=>document.getElementById(id);
for(const key of ['cat','pack']){
 for(const v of [...new Set(cards.map(c=>c.dataset[key]))].sort()) el(key).add(new Option(v,v))
}
function filterCards(){
 let n=0;const words=el('search').value.toLowerCase().trim().split(/\s+/);
 for(const card of cards){
 const d=card.dataset;
 card.hidden=
 ['cat','pack'].some(k=>el(k).value&&el(k).value!==d[k]) || !words.every(w=>d.q.includes(w));
 if(!card.hidden)n++}
 el('total').textContent=n+' / '+cards.length}
document.querySelector('nav').oninput=filterCards;filterCards()</script></html>""")
    temp.replace(path)
    print(path)


def exact(db, category, name):
    hits = [(label, row) for cat, label, row in query(db, [name], -1)
            if cat == category]
    matches = [(label, row) for label, row in hits if label.casefold() == name.casefold()]
    if len(matches) != 1:
        options = ", ".join(label for label, _ in hits)
        raise ValueError(f"Expected one exact {category} name. Matches: {options or 'none'}")
    return matches[0]
