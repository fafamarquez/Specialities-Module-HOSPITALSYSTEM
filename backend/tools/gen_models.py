# -*- coding: utf-8 -*-
"""Genera los modelos SQLAlchemy (Flask-SQLAlchemy) a partir del diccionario de datos de db.py."""
import re, sys
import db

TYPE = [(r"^BIGSERIAL$", "db.BigInteger"), (r"^SERIAL$", "db.Integer"), (r"^SMALLSERIAL$", "db.SmallInteger"),
        (r"^INTEGER$", "db.Integer"), (r"^SMALLINT$", "db.SmallInteger"), (r"^TEXT$", "db.Text"), (r"^BOOLEAN$", "db.Boolean"),
        (r"^DATE$", "db.Date"), (r"^TIME$", "db.Time"), (r"^TIMESTAMP$", "db.DateTime")]

def sqltype(t):
    for pat, rep in TYPE:
        if re.match(pat, t): return rep
    m = re.match(r"^VARCHAR\((\d+)\)$", t)
    if m: return f"db.String({m.group(1)})"
    m = re.match(r"^CHAR\((\d+)\)$", t)
    if m: return f"db.CHAR({m.group(1)})"
    m = re.match(r"^NUMERIC\((\d+),(\d+)\)$", t)
    if m: return f"db.Numeric({m.group(1)}, {m.group(2)}, asdecimal=True)"
    raise ValueError(t)

def indices():
    """Índices de db.INDEXES por tabla, para que Alembic autogenerate no intente borrarlos."""
    out = {}
    for sql in db.INDEXES:
        m = re.match(r"CREATE (UNIQUE )?INDEX (\w+) ON (\w+) \(([^)]*)\)(?: WHERE (.*?))?;", sql.split("--")[0].strip())
        uq, nombre, tabla, cols, where = m.groups()
        args = [f'"{nombre}"'] + [f'"{c.strip()}"' for c in cols.split(",")]
        if uq: args.append("unique=True")
        if where: args.append(f'postgresql_where=db.text("{where}")')
        out.setdefault(tabla, []).append("db.Index(" + ", ".join(args) + ")")
    return out


def camel(n): return "".join(p.capitalize() for p in n.split("_"))

def main(out):
    L = ['# -*- coding: utf-8 -*-',
         '"""Modelos generados a partir del diccionario de datos (Capítulo 5). No editar a mano:',
         'la lógica de negocio de cada entidad vive en app/models/dominio.py (mixins)."""',
         "from app.db import ConexionBD", "from app.models import dominio", "",
         "db = ConexionBD.get_instancia().db", "", "",
         "class _SinMixin:", "    pass", "", "",
         "def _mx(nombre):", "    return getattr(dominio, nombre + \"Mixin\", _SinMixin)", ""]
    names = []
    idx = indices()
    for t in db.ORDER:
        cn = camel(t); names.append(cn)
        L += ["", f"class {cn}(_mx(\"{cn}\"), db.Model):", f'    """{db.T[t]["desc"]}"""', f'    __tablename__ = "{t}"']
        args = []
        for e in db.T[t]["extra"]:
            m = re.match(r"UNIQUE \(([^)]*)\)$", e)
            if m:
                args.append("db.UniqueConstraint(" + ", ".join(f'"{c.strip()}"' for c in m.group(1).split(",")) + ")")
        args += idx.get(t, [])
        if args:
            L.append("    __table_args__ = (" + ", ".join(args) + ",)")
        for c, typ, cons, desc in db.T[t]["cols"]:
            p = db.parse(cons)
            args = [sqltype(typ)]
            if p["fk"]: args.append(f'db.ForeignKey("{p["fk"]}.{db.pk_of(p["fk"])}")')
            kw = []
            if p["pk"]: kw.append("primary_key=True")
            if p["uq"]: kw.append("unique=True")
            if p["nn"] and not p["pk"]: kw.append("nullable=False")
            if p["df"]: kw.append("server_default=db.FetchedValue()")
            L.append(f"    {c} = db.Column({', '.join(args + kw)})  # {desc}")
    L += ["", "", "TABLAS = {" + ", ".join(f'"{t}": {camel(t)}' for t in db.ORDER) + "}", ""]
    open(out, "w", encoding="utf-8").write("\n".join(L))
    print(len(names), "modelos")

if __name__ == "__main__":
    main(sys.argv[1])
