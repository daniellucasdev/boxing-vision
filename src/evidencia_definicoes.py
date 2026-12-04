"""Evidência na base MHdS para as definições em aberto (D1–D4 de validacoes_pendentes.md).

A base da v1.0 não tem subtipos nem direção, mas o que ela registrou diz como o anotador
trabalhava — e isso informa a decisão:

D1  guarda conta como ação?          → a base só tem n_defesa total: não mensurável por aqui.
D2  defesa sem ação marcada?         → linhas com t_defesa > 0 e n_defesa == 0 (e o inverso).
D3  mudança de direção conta 1 ou 2? → sem coluna de direção na base; vale a inferência do
                                       plano (n_deslocamento = trechos contínuos, 786/786).
D4  pausa/repetição iguais p/ os 2?  → compara, em cada luta × round, as linhas dos dois atletas:
                                       t_pausa, t_clinch, n_pausa e n_clinch idênticos = cópia.

Saída: docs/evidencia_definicoes.md e o resumo no terminal.
CLI:  python src/evidencia_definicoes.py
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from pathlib import Path

from base_mhds import carregar_base

REPO = Path(__file__).resolve().parent.parent
SAIDA = REPO / "docs" / "evidencia_definicoes.md"
TEMPOS = ("t_deslocamento", "t_ataque", "t_defesa", "t_clinch", "t_pausa")
CONTAGENS = ("n_deslocamento", "n_ataque", "n_defesa", "n_clinch", "n_pausa")


def tempo_sem_acao(base: list[dict]) -> dict[tuple[str, str], int]:
    """Linhas com tempo no estado e contagem zero (e o inverso), por estado."""
    out = defaultdict(int)
    for r in base:
        for t, n in zip(TEMPOS, CONTAGENS):
            if r[t] > 0 and r[n] == 0:
                out[(t, "tempo sem ação")] += 1
            if r[t] == 0 and r[n] > 0:
                out[(t, "ação sem tempo")] += 1
    return out


def pausas_por_round(base: list[dict]) -> list[dict]:
    """Um registro por luta × round com as linhas dos dois atletas (só rounds com exatamente 2)."""
    por = defaultdict(list)
    for r in base:
        por[(r["luta_id"], r["round"])].append(r)
    pares = []
    for (lid, rnd), rs in sorted(por.items(), key=lambda x: (int(x[0][0]), x[0][1])):
        if len(rs) == 2 and rs[0]["atleta"] != rs[1]["atleta"]:
            pares.append({"luta_id": lid, "round": rnd, "a": rs[0], "b": rs[1],
                          "competicao": rs[0]["competicao"]})
    return pares


def comparar_pausas(pares: list[dict]) -> dict:
    def igual(a, b, campo):
        return abs(a[campo] - b[campo]) < 0.005

    campos = ("t_pausa", "t_clinch", "t_pausa_v2", "t_total", "n_pausa", "n_clinch")
    iguais = {c: 0 for c in campos}
    tudo_igual = 0
    deltas = []
    por_competicao = defaultdict(lambda: {"n": 0, "t_pausa_igual": 0})
    for p in pares:
        a, b = p["a"], p["b"]
        for c in campos:
            if igual(a, b, c):
                iguais[c] += 1
        if all(igual(a, b, c) for c in campos):
            tudo_igual += 1
        deltas.append(abs(a["t_pausa"] - b["t_pausa"]))
        pc = por_competicao[p["competicao"]]
        pc["n"] += 1
        pc["t_pausa_igual"] += igual(a, b, "t_pausa")
    deltas.sort()
    return {
        "n": len(pares), "iguais": iguais, "tudo_igual": tudo_igual,
        "delta_mediana": statistics.median(deltas) if deltas else 0,
        "delta_p90": deltas[round(0.9 * (len(deltas) - 1))] if deltas else 0,
        "por_competicao": dict(por_competicao),
    }


def gerar(base: list[dict]) -> str:
    sem_acao = tempo_sem_acao(base)
    pares = pausas_por_round(base)
    comp = comparar_pausas(pares)
    n = comp["n"]

    md = ["# Evidência na base para as definições D1–D4", "",
          "Gerado por `python src/evidencia_definicoes.py`. A base da v1.0 registra só o total de "
          "cada estado (sem subtipo, sem direção), mas o padrão do que foi anotado informa as "
          "decisões em aberto em `validacoes_pendentes.md`.", ""]

    md += ["## D1 — guarda conta como 1 ação em n_defesa?", "",
           "**Não mensurável pela base**: a v1.0 só tem o total de ações defensivas. É pergunta "
           "para quem fez a v1.0.", ""]

    md += ["## D2 — pode haver trecho de defesa (ou outro estado) sem ação marcada?", "",
           f"Em {len(base)} linhas da base:", "",
           "| Estado | Tempo > 0 com contagem 0 | Contagem > 0 com tempo 0 |", "|---|---|---|"]
    for t in TEMPOS:
        md.append(f"| {t[2:]} | {sem_acao[(t, 'tempo sem ação')]} | {sem_acao[(t, 'ação sem tempo')]} |")
    defesa_zero = sem_acao[("t_defesa", "tempo sem ação")]
    md += ["", f"**Leitura:** {'a v1.0 registrou defesa sem ação em ' + str(defesa_zero) + ' rounds — o modo juiz pode aceitar (como já faz), com aviso.' if defesa_zero else 'nenhum round da base tem defesa sem ação: a v1.0 sempre marcou ao menos uma ação quando cronometrou defesa.'}", ""]

    md += ["## D3 — mudança de direção dentro de um deslocamento conta 1 ou 2?", "",
           "A base não tem direção (coluna nova da v2.0), então não decide. Vale a inferência já "
           "verificada no plano: 1 deslocamento = trecho contínuo (n_deslocamento ≤ soma das "
           "outras ações + 1 em 786/786 rounds) — o que sustenta contar **1** deslocamento e "
           "1 para cada direção, como está implementado.", ""]

    md += [f"## D4 — pausa e repetição são iguais para os dois atletas da mesma luta × round?", "",
           f"{n} lutas × round com exatamente 2 atletas comparados. Se o anotador copiasse a pausa "
           "de um atleta para o outro, os campos seriam idênticos:", "",
           "| Campo | Rounds com valor idêntico nos 2 atletas | % |", "|---|---|---|"]
    for c, v in comp["iguais"].items():
        md.append(f"| {c} | {v} | {100 * v / n:.0f}% |")
    md += ["", f"- Os **6 campos todos iguais** nos dois atletas: {comp['tudo_igual']} rounds "
           f"({100 * comp['tudo_igual'] / n:.0f}%).",
           f"- |Δ t_pausa| entre os atletas do mesmo round: mediana **{comp['delta_mediana']:.1f} s**, "
           f"p90 **{comp['delta_p90']:.1f} s**.",
           "- Por competição: " + "; ".join(
               f"{k}: {v['t_pausa_igual']}/{v['n']} com t_pausa igual ({100 * v['t_pausa_igual'] / v['n']:.0f}%)"
               for k, v in sorted(comp["por_competicao"].items())) + ".",
           f"- **As contagens batem muito mais que os tempos**: n_pausa igual em "
           f"{comp['iguais']['n_pausa']} rounds ({100 * comp['iguais']['n_pausa'] / n:.0f}%), n_clinch em "
           f"{comp['iguais']['n_clinch']} ({100 * comp['iguais']['n_clinch'] / n:.0f}%). Os dois lados da "
           "mesma luta veem os mesmos eventos de parada; o que diverge é o **cronômetro** de cada "
           f"anotador (|Δ t_pausa| mediana {comp['delta_mediana']:.1f} s, p90 {comp['delta_p90']:.1f} s "
           "por round). Esse é o ruído que a V2 vai medir formalmente — e o erro da E5 em pausa "
           "(~15 s por round nas 2 lutas do Pan) fica **acima** dele: confirma o P10 como prioridade.", ""]
    if comp["tudo_igual"] / n < 0.05:
        md += ["**Leitura:** o anotador da v1.0 anotava cada atleta de forma independente — as "
               "pausas divergem de atleta para atleta no mesmo round (é ruído de anotação, e é o "
               "que define o teto de precisão da V2). Manter independente (como hoje) reproduz a "
               "v1.0; copiar a pausa do outro atleta seria *mais* correto que a base, mas muda o "
               "processo e a comparação fica contra uma referência que não fez isso.", ""]
    else:
        md += ["**Leitura:** há rounds com pausa idêntica nos dois atletas — sinal de cópia em "
               "parte da base. Vale olhar esses casos antes de decidir se o modo juiz copia.", ""]

    resumo = (f"D2: defesa sem ação em {defesa_zero} rounds · D4: {comp['tudo_igual']}/{n} rounds "
              f"com pausa idêntica nos 2 atletas, |Δ t_pausa| mediana {comp['delta_mediana']:.1f} s")
    md += ["---", f"*Resumo: {resumo}*", ""]
    print(resumo + f" → {SAIDA.relative_to(REPO)}")
    return "\n".join(md)


def main() -> None:
    base = carregar_base()
    if not base:
        raise SystemExit("base não gerada — rode python src/base_mhds.py --xlsx ... antes")
    SAIDA.write_text(gerar(base), encoding="utf-8")


if __name__ == "__main__":
    main()
