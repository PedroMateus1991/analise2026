"""Gatilho do Renko menor (15R / 20R) depois do toque numa media do 23R.

Para cada 1o toque de um movimento (cl_ordem == 1) em semanas/toques_<d1>_23R.csv:
  - reconstroi o Renko de 15R (75 pts) e de 20R (100 pts) do dia (grade ancorada no 1o preco do dia);
  - gatilho = 1o tijolo a favor (baixa na venda, alta na compra) formado depois do toque, ate W minutos depois;
  - o trade e descartado se a media foi rompida por 2 tijolos de 23R (230 pts) antes do gatilho;
  - entrada = fechamento do tijolo gatilho; stop fixo (100/150/230 pts) ou estrutural (alem da extremidade
    do toque ate o gatilho) e gain (345/575/805 pts); janela ate 14:00.
Saida: semanas/gatilho_<d1>_23R.csv (uma linha por toque, colunas g_<R>_<W>_<stop>_<gain>).

Uso: python -I gatilho.py --dias 2026-11-23,2026-11-24,...
"""
import argparse
import csv
import os

import numpy as np

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import renko

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
Z = 115
RENKOS = {15: 75, 20: 100}
# deslocamento da grade (pts) em relacao ao 1o preco do dia, calibrado na legenda do Profit (15R: MME 20 e 72 em 27/11, erro < 5 pts)
GRADE = {15: 10, 20: 0}
ESPERAS = (10, 30, 60)  # minutos
STOPS = ("100", "150", "230", "est")
GAINS = (345, 575, 805)
FIM = 14 * 3600


def seg(h):
    p = [int(x) for x in h.split(":")]
    return p[0] * 3600 + p[1] * 60 + (p[2] if len(p) > 2 else 0)


def hms(s):
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def resultado(ps, entrada, lado, stop_pts, gain_pts):
    """Primeiro a ser atingido (stop ou gain) em pontos; sem nenhum, fecha na ultima cotacao."""
    fav = (entrada - ps) if lado == "V" else (ps - entrada)
    ig = int(np.searchsorted(np.maximum.accumulate(fav), gain_pts, "left"))
    is_ = int(np.searchsorted(np.maximum.accumulate(-fav), stop_pts, "left"))
    n = len(ps)
    if ig >= n and is_ >= n:
        return float(fav[-1])
    return float(gain_pts) if ig < is_ else float(-stop_pts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dias", required=True)
    ap.add_argument("--ticks", type=int, default=23, help="Renko de 5 min da semana (ticks)")
    args = ap.parse_args()
    global Z
    Z = args.ticks * 5
    esc = Z / 115.0  # stops e gains em pts equivalentes ao 23R (rotulos das colunas), escalados ao tijolo da semana
    dias = [d.strip() for d in args.dias.split(",")]
    src = os.path.join(RAIZ, "semanas", f"toques_{dias[0]}_{args.ticks}R.csv")
    with open(src, encoding="utf-8") as fh:
        ev = [r for r in csv.DictReader(fh, delimiter=";") if r["cl_ordem"] == "1"]
    cache = {}
    for d in dias:
        rows = renko.load(os.path.join(RAIZ, "dados", f"precos_{d}.csv"))
        rows = [(t, p) for t, p, _ in rows if t[:1].isdigit()]
        ts = np.array([seg(t) for t, _ in rows])
        ps = np.array([p for _, p in rows], float)
        br = {}
        for k, size in RENKOS.items():
            rr = [(rows[0][0], rows[0][1] + GRADE[k])] + list(rows[1:]) if GRADE[k] else rows
            b, _ = renko.build(rr, size)
            br[k] = [(seg(t), c, dr) for t, o, c, dr in b]
        cache[d] = (ts, ps, br)
    cab = ["dia", "hora", "media", "lado", "nivel", "base_res"]
    cols = []
    for k in RENKOS:
        for w in ESPERAS:
            cols += [f"g_{k}_{w}_hora", f"g_{k}_{w}_entrada", f"g_{k}_{w}_dist"]
            cols += [f"g_{k}_{w}_{s}_{g}" for s in STOPS for g in GAINS]
    out = []
    for r in ev:
        d, lado, nivel = r["dia"], r["lado"], float(r["nivel"])
        ts, ps, br = cache[d]
        t0 = seg(r["hora"])
        j0 = int(np.searchsorted(ts, t0, "right"))
        linha = {"dia": d, "hora": r["hora"], "media": r["media"], "lado": lado, "nivel": int(nivel),
                 "base_res": r["a_S2_T5"]}
        for k in RENKOS:
            fav_dir = -1 if lado == "V" else 1
            for w in ESPERAS:
                pref = f"g_{k}_{w}_"
                alvo = next((b for b in br[k] if b[0] > t0 and b[2] == fav_dir), None)
                vazio = True
                if alvo is not None and alvo[0] <= t0 + w * 60 and alvo[0] < FIM:
                    jt = int(np.searchsorted(ts, alvo[0], "right"))
                    entrada = alvo[1]
                    janela = ps[j0:jt] if jt > j0 else ps[j0:j0 + 1]
                    ext = float(janela.max()) if lado == "V" else float(janela.min())
                    exceed = (ext - nivel) if lado == "V" else (nivel - ext)
                    jend = int(np.searchsorted(ts, FIM, "left"))
                    if exceed < 2 * Z and jend - jt > 1:
                        vazio = False
                        dist = abs(ext - entrada)
                        linha[pref + "hora"] = hms(alvo[0])
                        linha[pref + "entrada"] = int(entrada)
                        linha[pref + "dist"] = int(dist)
                        fut = ps[jt:jend]
                        for s in STOPS:
                            sp = max(dist, 1.0) if s == "est" else round(float(s) * esc / 5) * 5.0
                            for g in GAINS:
                                linha[f"{pref}{s}_{g}"] = resultado(fut, entrada, lado, sp, round(g * esc / 5) * 5.0)
                if vazio:
                    linha[pref + "hora"] = ""
        out.append(linha)
    dst = os.path.join(RAIZ, "semanas", f"gatilho_{dias[0]}_{args.ticks}R.csv")
    with open(dst, "w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh, delimiter=";")
        wr.writerow(cab + cols)
        for l in out:
            wr.writerow([l.get(c, "") for c in cab + cols])
    print(dst, len(out), "toques")
    for k in RENKOS:
        for w in ESPERAS:
            ok = [l for l in out if l.get(f"g_{k}_{w}_hora")]
            xs = [l[f"g_{k}_{w}_150_575"] for l in ok]
            if xs:
                print(f"  {k}R espera {w:>2} min: gatilhos {len(ok)}/{len(out)}  stop150/gain575: "
                      f"acerto {np.mean([x > 0 for x in xs]):.0%}  exp {np.mean(xs):.0f} pts  total {sum(xs):.0f}")


if __name__ == "__main__":
    main()
