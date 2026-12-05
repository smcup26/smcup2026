#!/usr/bin/env python3
"""Bangun bagan-pohon.html dari bagan.json.

    python3 buat-bagan-pohon.py

Menggambar pohon per kategori, menandai pemenang (tebal) dan meneruskan
nama ke babak berikutnya sesuai isi bagan.json.
"""

import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
BAGAN = HERE / "bagan.json"
OUT = HERE / "bagan-pohon.html"

KAT = [("GANDA PUTRA", "ganda-putra"), ("GANDA PUTRI", "ganda-putri"),
       ("GANDA CAMPURAN", "ganda-campuran")]
LANE = {"Play-off": 8, "Perempat Final": 290, "Semifinal": 572, "Final": 854}
W, H = 210, 56


def esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def potong(s, n=27):
    s = str(s or "")
    return s if len(s) <= n else s[: n - 1] + "…"


def susun(ms):
    by_id = {m["id"]: m for m in ms}
    final = next(m for m in ms if m["ronde"] == "Final")
    y, daun = {}, []

    def walk(m):
        anak = []
        for i, ref in enumerate(m.get("dari") or [None, None]):
            src = by_id.get(ref)
            if src is not None and src["ronde"] != "Perebutan Juara 3":
                if src["ronde"] == "Play-off":
                    if src["id"] not in y:
                        y[src["id"]] = len(daun)
                        daun.append(("po", src))
                    anak.append(y[src["id"]])
                else:
                    anak.append(walk(src))
            elif ref and str(ref).startswith("BYE"):
                y[f"{m['id']}-{i}"] = len(daun)
                daun.append(("bye", (m, i)))
                anak.append(y[f"{m['id']}-{i}"])
            else:
                anak.append(None)
        nil = [a for a in anak if a is not None]
        y[m["id"]] = sum(nil) / len(nil) if nil else 0
        return y[m["id"]]

    walk(final)
    return y, daun, by_id, final


def pemenang(ms):
    """Tentukan sisi pemenang: nama yang muncul di laga berikutnya."""
    by_id = {m["id"]: m for m in ms}
    out = {}
    for m in ms:
        for c in ms:
            for i, ref in enumerate(c.get("dari") or [None, None]):
                if ref != m["id"]:
                    continue
                sisi_c = c.get("tim_a") if i == 0 else c.get("tim_b")
                if sisi_c and sisi_c == m.get("tim_a"):
                    out[m["id"]] = "A"
                elif sisi_c and sisi_c == m.get("tim_b"):
                    out[m["id"]] = "B"
    return out


def kartu(m, x, y, menang):
    a, b = m.get("tim_a"), m.get("tim_b")
    skor = (m.get("skor") or "").strip()
    sa, sb = ("", "")
    if "-" in skor:
        bagian = [s.strip() for s in skor.split("-")]
        if len(bagian) >= 2:
            sa, sb = bagian[0], bagian[-1]

    def baris(nama, sisi, yy):
        if nama:
            tebal = "700" if menang == sisi else "600"
            warna = "#1A4973" if menang == sisi else "#4E5D6C"
            isi = esc(potong(nama))
        else:
            tebal, warna, isi = "600", "#93A2B1", "TBD"
        return (f'<text x="{x + 16}" y="{yy}" font-size="10.5" fill="{warna}" '
                f'font-weight="{tebal}"><title>{esc(nama or "TBD")}</title>{isi}</text>')

    return (
        f'<rect x="{x}" y="{y - H/2}" width="{W}" height="{H}" rx="9" fill="#fff" '
        f'stroke="#1A4973" stroke-width="1.6"/>'
        f'<rect x="{x}" y="{y - H/2}" width="6" height="{H}" rx="3" fill="#1A4973"/>'
        + baris(a, "A", y - 8)
        + baris(b, "B", y + 14)
        + f'<line x1="{x + 12}" y1="{y + 3}" x2="{x + W - 12}" y2="{y + 3}" stroke="#E2E8EF"/>'
        + f'<text x="{x + W - 8}" y="{y - 8}" font-size="12" fill="#8A97A5" '
          f'text-anchor="end">{esc(sa) or "–"}</text>'
        + f'<text x="{x + W - 8}" y="{y + 14}" font-size="12" fill="#8A97A5" '
          f'text-anchor="end">{esc(sb) or "–"}</text>'
        + f'<text x="{x + 8}" y="{y - H/2 - 5}" font-size="8.2" fill="#1A4973" '
          f'opacity=".6" font-weight="700">{esc(m["id"])} · {esc(m.get("jam",""))} · '
          f'Lap. {esc(m.get("lapangan",""))}</text>'
    )


def bye_kartu(x, y):
    return (f'<rect x="{x}" y="{y - 18}" width="{W}" height="36" rx="8" fill="#F1F4F7" '
            f'stroke="#C7D2DD" stroke-dasharray="4 4"/>'
            f'<text x="{x + 14}" y="{y + 5}" font-size="13" font-weight="700" '
            f'fill="#93A2B1" letter-spacing="1">BYE</text>')


def svg_kat(kat, matches):
    ms = [m for m in matches if m["kat"] == kat]
    y, daun, by_id, final = susun(ms)
    menang = pemenang(ms)

    n = len(daun)
    atas, gap = 76, 86
    tinggi = int(atas * 2 + (n - 1) * gap + W * 0)

    def pos(i):
        return atas + i * gap

    # konsumen untuk konektor
    konsumen = {}
    for m in ms:
        for i, ref in enumerate(m.get("dari") or [None, None]):
            if ref in by_id:
                konsumen[ref] = m

    out = []
    # konektor dulu agar di belakang kartu
    for m in ms:
        if m["ronde"] in ("Play-off", "Perebutan Juara 3"):
            continue
        xk = LANE[m["ronde"]]
        ym = pos(y[m["id"]])
        for i, ref in enumerate(m.get("dari") or [None, None]):
            if ref in by_id:
                src = by_id[ref]
                xs = LANE[src["ronde"]]
                ya = pos(y[src["id"]])
            elif ref:
                xs = 10
                ya = pos(y[f"{m['id']}-{i}"])
            else:
                continue
            out.append(f'<path d="M{xs + W},{ya} H{xk - 45} V{ym} H{xk}" '
                       f'fill="none" stroke="#9FB2C4" stroke-width="1.4"/>')

    # kartu
    for i, (jenis, isi) in enumerate(daun):
        yy = pos(i)
        if jenis == "po":
            out.append(kartu(isi, 10, yy, menang.get(isi["id"])))
        else:
            out.append(bye_kartu(10, yy))

    for m in ms:
        if m["ronde"] in ("Play-off", "Perebutan Juara 3"):
            continue
        out.append(kartu(m, LANE[m["ronde"]], pos(y[m["id"]]), menang.get(m["id"])))

    return (f'<div class="tree-scroll"><svg viewBox="0 0 1080 {tinggi}" width="1080" '
            f'height="{tinggi}" xmlns="http://www.w3.org/2000/svg" '
            f'font-family="Arial,Helvetica,sans-serif">' + "".join(out) + "</svg></div>"), len(ms)


if __name__ == "__main__":
    data = json.loads(BAGAN.read_text(encoding="utf-8"))
    bagian = []
    for kat, slug in KAT:
        svg, jml = svg_kat(kat, data["matches"])
        p3 = next((m for m in data["matches"]
                   if m["kat"] == kat and m["ronde"] == "Perebutan Juara 3"), None)
        p3_html = ""
        if p3:
            p3_html = (f'<div class="p3-card"><div class="p3-title">Perebutan Juara 3</div>'
                       f'<div class="p3-line">{p3["id"]} · {p3.get("jam","")} · '
                       f'Lap. {p3.get("lapangan","")}</div>'
                       f'<div class="p3-line">Kalah semifinal 1 <b>vs</b> kalah semifinal 2</div>'
                       f'</div>')
        bagian.append(f'''
  <section class="kat-block" id="{slug}">
    <div class="kat-head">
      <h3>{kat.title()}</h3>
      <span class="kat-meta">{jml} pertandingan</span>
    </div>
    {svg}
    {p3_html}
  </section>''')

    html = f"""<!DOCTYPE html>
<html lang="id"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bagan Pertandingan — SM CUP 2026</title>
<link rel="stylesheet" href="style.css">
<style>
.tree-wrap{{max-width:1180px;margin:0 auto;padding:0 20px}}
.tree-head{{padding:34px 0 8px}}
.tree-head .kick{{font-weight:800;font-size:12px;letter-spacing:.24em;opacity:.55}}
.tree-head h1{{font-family:'Display';font-size:44px;line-height:.95;margin-top:8px}}
.tree-head p{{font-size:14px;opacity:.7;margin-top:10px;line-height:1.6;max-width:660px}}
.legend{{display:flex;gap:18px;flex-wrap:wrap;margin-top:16px;font-size:12px;font-weight:700;opacity:.7}}
.legend span{{display:inline-flex;align-items:center;gap:7px}}
.sw{{width:22px;height:12px;border-radius:3px;display:inline-block}}
.kat-block{{margin-top:40px}}
.kat-head{{display:flex;justify-content:space-between;align-items:baseline;border-bottom:3px solid var(--navy);padding-bottom:10px}}
.kat-head h3{{font-family:'Display';font-size:24px}}
.kat-meta{{font-weight:700;font-size:12px;letter-spacing:.12em;opacity:.55}}
.tree-scroll{{overflow-x:auto;padding:22px 0 10px}}
.tree-scroll svg{{display:block}}
.kat-tabel{{margin-top:10px;font-size:12.5px;opacity:.6}}
.p3-card{{margin-top:14px;border:1.5px dashed #C7D2DD;background:#fff;border-radius:10px;padding:14px 18px;display:flex;flex-wrap:wrap;gap:8px 22px;align-items:baseline}}
.p3-title{{font-weight:800;font-size:13px;letter-spacing:.06em;color:#1A4973}}
.p3-line{{font-size:13px;color:#22303C}}
.p3-line b{{color:#1A4973}}
</style></head>
<body>
<header class="site-head">
  <div class="wrap head-in">
    <a class="brand" href="index.html"><img src="assets/logo.png" alt="LPDP UGM"><span class="brand-t">SM CUP <b>2026</b></span></a>
    <nav class="menu" id="menu">
      <a href="bagan.html">Bagan</a>
      <a href="index.html#kategori">Kategori</a>
      <a href="index.html#jadwal">Jadwal</a>
    </nav>
  </div>
</header>

<div class="tree-wrap">
  <div class="tree-head">
    <div class="kick">SM CUP 2026 · BAGAN PERTANDINGAN</div>
    <h1>BAGAN PERTANDINGAN</h1>
    <p>Alur dibaca dari kiri ke kanan. Nama <b>tebal</b> adalah pemenang yang sudah lolos ke babak berikutnya; TBD berarti belum ditentukan. Kode laga, jam, dan lapangan tertera di atas setiap kotak.</p>
    <div class="legend">
      <span><i class="sw" style="background:#fff;border:1.6px solid #1A4973"></i> Pertandingan</span>
      <span><i class="sw" style="background:#F1F4F7;border:1px dashed #C7D2DD"></i> BYE</span>
      <span><b style="color:#1A4973">Tebal</b> = pemenang</span>
    </div>
  </div>
{"".join(bagian)}
</div>
</body></html>
"""
    OUT.write_text(html, encoding="utf-8")
    print("bagan-pohon.html ditulis")
