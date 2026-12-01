#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор A4-альбомных (landscape) шпаргалок по испанскому из CSV.

Формат CSV (как в "ESPANOL - verbos reflexivos.csv"):
  блок из 4 строк:
    строка 1: заголовки глаголов "INFINITIVO - ПЕРЕВОД,,,,INFINITIVO - ПЕРЕВОД,..."
    строки 2-4: пары (местоимение, форма) по 2 пары на глагол (Yo.. / Nosotros.., Tú.. / Vosotros.., Él.. / Ellos | Ustedes..)
"""
import argparse
import html
import re
import sys


def parse_blocks(lines):
    verbs = []          # список всех глаголов: {'es':..., 'ru':..., 'rows': [ [ (pron,form)x4? ...], ... ] }
    header_re = re.compile(r"\s-\s")

    def is_header_line(cells):
        return any(header_re.search(c) for c in cells if c.strip())

    def split_cells(line):
        return [c.strip() for c in line.rstrip("\n").split(",")]

    i = 0
    while i < len(lines):
        cells = split_cells(lines[i])
        if not is_header_line(cells):
            i += 1
            continue
        headers = [c for c in cells if c.strip()]
        block_verbs = []
        for h in headers:
            if " - " in h:
                es, ru = h.split(" - ", 1)
                block_verbs.append({"es": es.strip(), "ru": ru.strip(), "rows": []})
            elif block_verbs:
                # запятая внутри перевода: фрагмент без " - " дописываем к предыдущему переводу
                block_verbs[-1]["ru"] += ", " + h.strip()
        if not block_verbs:
            i += 1
            continue
        # собираем строки спряжения (3 строки + опциональная строка Gerundio/Participio)
        j = i + 1
        while j < len(lines) and len(block_verbs[0]["rows"]) < 4:
            cells_j = split_cells(lines[j])
            if is_header_line(cells_j):
                break
            if not any(c.strip() for c in cells_j):
                j += 1
                continue
            for k in range(0, len(cells_j) - 3, 4):
                idx = k // 4
                if idx >= len(block_verbs):
                    continue
                g = cells_j[k:k + 4]
                if any(x for x in g):
                    if len(g) == 4:
                        block_verbs[idx]["rows"].append((g[0], g[1], g[2], g[3]))
                    elif len(g) == 2:
                        block_verbs[idx]["rows"].append((g[0], g[1], "", ""))
            j += 1
        for v in block_verbs:
            v["ger"], v["part"] = "", ""
            conj = []
            for r in v["rows"]:
                if r[0].strip() == "Gerundio" and r[2].strip() == "Participio":
                    v["ger"], v["part"] = r[1].strip(), r[3].strip()
                else:
                    conj.append(r)
            v["rows"] = conj
            if v["rows"]:
                verbs.append(v)
        i = j
    return verbs


def esc(s):
    return html.escape(s, quote=False)


def sort_key(es):
    # испанский порядок: ñ — отдельная буква после n
    return es.casefold().replace("ñ", "n\ue000")


def dedupe_sort(verbs):
    seen = set()
    uniq = []
    for v in verbs:
        k = sort_key(v["es"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(v)
    uniq.sort(key=lambda v: sort_key(v["es"]))
    return uniq


def build_card(v):
    # ячейка внешней таблицы: компактный блок глагола в ч/б
    ru = v["ru"].upper()
    rows = "".join(
        f'<tr><th>{esc(p1)}</th><td>{esc(f1)}</td>'
        f'<th>{esc("Ellos" if "Ellos" in p2 else p2)}</th><td>{esc(f2)}</td></tr>'
        for (p1, f1, p2, f2) in v["rows"]
    )
    has_gp = bool(v.get("ger") or v.get("part"))
    gp = (
        f'<div class="gp">Gerundio: <b>{esc(v.get("ger", ""))}</b>'
        f' · Participio: <b>{esc(v.get("part", ""))}</b></div>'
        if has_gp else ""
    )
    cls = "v withgp" if has_gp else "v"
    return (
        f'<td class="{cls}">'
        f'<div class="h"><span class="es">{esc(v["es"])}</span>'
        f'<span class="ru">{esc(ru)}</span></div>'
        f'{gp}'
        f'<table class="c"><tbody>{rows}</tbody></table>'
        f'</td>'
    )


def build_pages(verbs, cols=4, rows=9, title="ESPAÑOL — VERBOS REFLEXIVOS", sub="испанские возвратные глаголы · спряжение"):
    per_page = cols * rows
    pages = []
    total_pages = (len(verbs) + per_page - 1) // per_page
    for idx in range(0, len(verbs), per_page):
        chunk = verbs[idx:idx + per_page]
        pagenum = idx // per_page + 1
        trs = []
        for r in range(rows):
            cells = []
            for c in range(cols):
                vi = r * cols + c
                cells.append(build_card(chunk[vi]) if vi < len(chunk) else '<td class="fill"></td>')
            trs.append('<tr>' + "".join(cells) + '</tr>')
        header = (
            f'<div class="pagehead">'
            f'<span class="pt-title">{esc(title)}</span>'
            f'<span class="pt-sub">{esc(sub)} · стр. {pagenum} из {total_pages}</span>'
            f'</div>'
        )
        pages.append(
            f'<section class="page">\n{header}\n'
            f'<table class="outer"><tbody>{"".join(trs)}</tbody></table>\n</section>'
        )
    return "\n".join(pages)


CSS = """
@page { size: A4 landscape; margin: 6mm; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #ffffff; }
body { font-family: -apple-system, "Segoe UI", "Helvetica Neue", Arial, sans-serif; color: #000000; }
.page {
  width: 285mm;
  margin: 0 auto 2mm auto;
  background: #ffffff;
  page-break-after: always;
  break-after: page;
}
.pagehead {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  border-bottom: 0.5mm solid #000;
  padding-bottom: 0.8mm;
  margin-bottom: 1.2mm;
}
.pt-title { font-weight: 800; font-size: 11pt; letter-spacing: 0.3px; }
.pt-sub { font-size: 7.5pt; color: #333333; }
table.outer { width: 100%; table-layout: fixed; border-collapse: collapse; }
table.outer > tbody > tr > td {
  border: 0.25mm solid #000;
  padding: 0;
  height: 21mm;
  vertical-align: top;
}
table.outer > tbody > tr > td.fill { border: 0; }
.h {
  border-bottom: 0.25mm solid #000;
  padding: 0.4mm 0.9mm 0.5mm;
  line-height: 1.1;
  white-space: nowrap;
  height: 5.6mm;
  overflow: hidden;
}
.h .es { font-weight: 800; font-size: 12pt; margin-right: 1.5mm; }
.h .ru { font-size: 7.5pt; font-weight: 400; }
.gp {
  border-bottom: 0.25mm solid #000;
  padding: 0.15mm 0.9mm 0.25mm;
  line-height: 1.1;
  white-space: nowrap;
  font-size: 7pt;
  font-weight: 400;
  height: 3.2mm;
  overflow: hidden;
}
.gp b { font-weight: 700; }
table.c {
  width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
  height: calc(100% - 5.6mm);
}
td.v.withgp table.c { height: calc(100% - 8.8mm); }
td.v.withgp table.c th, td.v.withgp table.c td { padding: 0.1mm 0.9mm; }
table.c th, table.c td {
  text-align: left;
  padding: 0.25mm 0.9mm;
  font-size: 8.5pt;
  line-height: 1.15;
  height: auto;
  vertical-align: middle;
  white-space: nowrap;
}
table.c th { font-weight: 400; border-right: 0.25mm solid #000; }
table.c td { font-weight: 700; }
table.c th:nth-child(1) { width: 9.5%; }
table.c td:nth-child(2) { width: 31%; }
table.c th:nth-child(3) { width: 21%; }
table.c td:nth-child(4) { width: 38.5%; }
table.c tr + tr th, table.c tr + tr td { border-top: 0.15mm solid #b0b0b0; }
@media print {
  html, body, .page { background: #ffffff; }
  .page { margin: 0; }
  .page:last-child { break-after: auto; page-break-after: auto; }
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?", default="ESPANOL - verbos reflexivos.csv")
    ap.add_argument("-o", "--out", default="verbos_reflexivos.html")
    ap.add_argument("--cols", type=int, default=4, help="глаголов в ширину")
    ap.add_argument("--rows", type=int, default=9, help="глаголов в высоту")
    ap.add_argument("--title", default="ESPAÑOL — VERBOS REFLEXIVOS")
    ap.add_argument("--sub", default="испанские возвратные глаголы · спряжение")
    args = ap.parse_args()

    with open(args.csv, encoding="utf-8-sig") as f:
        lines = f.readlines()

    verbs = parse_blocks(lines)
    if not verbs:
        sys.exit("Не удалось разобрать глаголы из CSV")
    verbs = dedupe_sort(verbs)

    doc = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>{esc(args.csv)}</title>
<style>
{CSS}
</style>
</head>
<body>
{build_pages(verbs, args.cols, args.rows, args.title, args.sub)}
<script>
window.addEventListener('load', function () {{
  var RU_MIN = 5.5, ES_MIN = 7, CELL_MIN = 5.5;
  function px(style) {{ return parseFloat(style.fontSize); }}
  document.querySelectorAll('.page').forEach(function (page) {{
    page.querySelectorAll('.h').forEach(function (h) {{
      var es = h.querySelector('.es'), ru = h.querySelector('.ru');
      if (!es || !ru) return;
      ru.style.fontSize = ''; es.style.fontSize = '';
      while (h.scrollWidth > h.clientWidth && px(getComputedStyle(ru)) > RU_MIN) {{
        ru.style.fontSize = (px(getComputedStyle(ru)) - 0.25) + 'px';
      }}
      while (h.scrollWidth > h.clientWidth && px(getComputedStyle(es)) > ES_MIN) {{
        es.style.fontSize = (px(getComputedStyle(es)) - 0.25) + 'px';
      }}
    }});
    page.querySelectorAll('.gp').forEach(function (gp) {{
      gp.style.fontSize = '';
      while (gp.scrollWidth > gp.clientWidth && px(getComputedStyle(gp)) > RU_MIN) {{
        gp.style.fontSize = (px(getComputedStyle(gp)) - 0.25) + 'px';
      }}
    }});
    page.querySelectorAll('table.c th, table.c td').forEach(function (c) {{
      c.style.fontSize = '';
      while (c.scrollWidth > c.clientWidth && px(getComputedStyle(c)) > CELL_MIN) {{
        c.style.fontSize = (px(getComputedStyle(c)) - 0.25) + 'px';
      }}
    }});
  }});
}});
</script>
</body>
</html>
"""
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"Глаголов: {len(verbs)}")
    print(f"Сетка: {args.cols} x {args.rows} на страницу")
    print(f"Страниц: {(len(verbs) + args.cols * args.rows - 1) // (args.cols * args.rows)}")
    print(f"Файл: {args.out}")


if __name__ == "__main__":
    main()