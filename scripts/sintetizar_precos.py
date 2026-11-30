"""Cria precos_AAAA-MM-DD.csv APROXIMADOS a partir do export de 1 minuto do Profit.

Usado so para AQUECER as medias (o Profit nao guarda os ticks de dias antigos). Cada barra de 1 minuto vira
4 pontos: abertura, depois minima e maxima (nesta ordem se a barra fechou em alta, ao contrario se fechou em
baixa) e fechamento, espacados dentro do minuto. Os dias gerados sao listados em dados/SINTETICOS.txt.

Uso: python -I sintetizar_precos.py --csv ../dados/WINZ26_F_0_1min_02-11-2026_13-11-2026.csv
"""
import argparse
import csv
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.normpath(os.path.join(AQUI, "..", "dados"))


def num(x):
    return float(x.replace(".", "").replace(",", ".")) if "," in x and "." in x else float(x.replace(",", "."))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--so_se_faltar", action="store_true", help="nao sobrescreve dias que ja tem precos_ real")
    args = ap.parse_args()
    por_dia = {}
    with open(args.csv, encoding="latin-1") as fh:
        for r in csv.reader(fh, delimiter=";"):
            if len(r) < 7:
                continue
            d, m, a = r[1].split("/")
            por_dia.setdefault(f"{a}-{m}-{d}", []).append((r[2], num(r[3]), num(r[4]), num(r[5]), num(r[6])))
    sint = []
    for dia, barras in sorted(por_dia.items()):
        destino = os.path.join(DADOS, f"precos_{dia}.csv")
        if args.so_se_faltar and os.path.exists(destino):
            continue
        barras.sort()
        linhas, ultimo = [], None
        for hora, o, h, l, c in barras:
            hh, mm, _ = hora.split(":")
            base = int(hh) * 3600 + int(mm) * 60
            seq = [o, l, h, c] if c >= o else [o, h, l, c]
            for i, p in enumerate(seq):
                if p != ultimo:
                    t = base + i * 15
                    linhas.append(f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d};{int(round(p))};1;Comprador")
                    ultimo = p
        with open(destino, "w", encoding="latin-1", newline="\n") as fh:
            fh.write("\n".join(linhas) + "\n")
        sint.append(dia)
        print(destino, len(linhas), "pontos")
    if sint:
        arq = os.path.join(DADOS, "SINTETICOS.txt")
        atuais = set(open(arq).read().split()) if os.path.exists(arq) else set()
        with open(arq, "w") as fh:
            fh.write("\n".join(sorted(atuais | set(sint))) + "\n")


if __name__ == "__main__":
    main()
