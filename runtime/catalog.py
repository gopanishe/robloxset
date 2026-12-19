"""Private, local asset index. Never copy the asset pack into the project."""

import csv
import html
import json
import sqlite3
from contextlib import closing


def index(folder, version):
    db = folder.parent / "catalog.db"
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
        for file in sorted(folder.rglob("CATALOG.csv")):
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
        counts = conn.execute(
            "SELECT category,count(*) FROM resources GROUP BY category"
        ).fetchall()
        if not counts:
            raise ValueError("No catalogues")
        print(counts)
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
    with path.open("w", encoding="utf-8") as out:
        out.write("""<!doctype html><meta charset=utf-8><title>Robloxset · Local library</title>
<style>body{background:#101820;color:#eef;font:15px system-ui;margin:3vw}
header{position:sticky;top:0;background:#101820;padding:14px 0}input{padding:12px;width:55%;border:0;border-radius:8px}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
article{background:#1b2939;border-radius:12px;padding:16px;overflow-wrap:anywhere}
img{width:100%;aspect-ratio:4/3;object-fit:contain}a{color:#74ebc8}small{color:#b4c6de}</style>
<header><h2>Robloxset / LihFolk</h2><input placeholder="Search · wood, sky, badge…" oninput="filterCards(this.value)"> <span id="total"></span></header><main>""")
        for cat, label, row in query(db, [], -1):
            terms = esc(" ".join([cat, *map(str, row.values())]).lower())
            out.write(
                f'<article data-q="{terms}"><small>{esc(cat)}</small><h3>{esc(label)}</h3>'
            )
            if cat in ("Materials", "Skies"):
                row["preview"] = row["path"] + "/preview.jpg"
            for key in ("strip", "preview", "path", "rbxmx", "turntable"):
                if not row.get(key):
                    continue
                target = (folder / row[key]).resolve()
                if not target.is_relative_to(folder) or not target.exists():
                    continue
                url = esc(target.as_uri())
                if target.suffix.lower() in (".png", ".jpg", ".jpeg"):
                    out.write(f'<img loading="lazy" src="{url}" alt="">')
                else:
                    out.write(f'<a href="{url}">{key}</a> ')
            out.write(
                "<p>"
                + esc(
                    str(
                        row.get("tags") or row.get("theme") or row.get("category") or ""
                    )
                )
                + "</p>"
            )
            if row.get("tris"):
                out.write(esc(row["tris"]) + " tris")
            out.write("</article>")
        out.write(r"""</main><script>
function filterCards(q){let n=0;const words=q.toLowerCase().trim().split(/\s+/);
for(const card of document.querySelectorAll('article')){
card.hidden=!words.every(w=>card.dataset.q.includes(w));if(!card.hidden)n++}
document.querySelector('#total').textContent=n}filterCards('')</script>""")
    print(path)
