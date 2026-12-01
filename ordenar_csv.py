#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Чистит и сортирует CSV по алфавиту, сохраняя формат блоков из 4 строк
(строка заголовков + 3 строки спряжения).
- убирает дубли по инфинитиву (исп.)
- чинит известные опечатки
"""
import argparse
import sys

import generar_html as g


def fix_typos(verbs):
    FIX = {"DESPERDIRSE": "DESPEDIRSE"}
    for v in verbs:
        if v["es"] in FIX:
            v["es"] = FIX[v["es"]]
    return verbs


def verbs_to_csv(verbs, slots=5):
    lines = []
    for i in range(0, len(verbs), 4):
        block = verbs[i:i + 4]
        # строка заголовков: слот из `slots` ячеек на глагол
        header_cells = []
        for v in block:
            header_cells += [f"{v['es']} - {v['ru']}"] + [""] * (slots - 1)
        lines.append(",".join(header_cells))
        # строки спряжения: по 4 ячейки на глагол (пара местоимение|форма)
        for row_idx in range(3):
            data_cells = []
            for v in block:
                p1, f1, p2, f2 = v["rows"][row_idx]
                data_cells += [p1, f1, p2, f2]
            lines.append(",".join(data_cells))
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?", default="ESPANOL - verbos reflexivos.csv")
    ap.add_argument("-o", "--out", default=None,
                    help="куда записать (по умолчанию тот же файл)")
    args = ap.parse_args()

    out = args.out or args.csv
    with open(args.csv, encoding="utf-8-sig") as f:
        verbs = g.parse_blocks(f.readlines())
    if not verbs:
        sys.exit("Не удалось разобрать глаголы")
    verbs = g.dedupe_sort(fix_typos(verbs))
    with open(out, "w", encoding="utf-8") as f:
        f.write(verbs_to_csv(verbs))
    print(f"Глаголов после чистки: {len(verbs)}")
    print(f"Файл: {out}")


if __name__ == "__main__":
    main()