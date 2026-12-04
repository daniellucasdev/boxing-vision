"""Auditoria da base MHdS — itens B1 e B2 do formulário de validações pendentes.

B1 — rounds copiados: a conversão marca na coluna `duplicata` toda linha cujos 10 números
     (5 tempos + 5 contagens) são idênticos aos de outra. Aqui eles são listados em pares.
B2 — agrupamento por `luta_id`: a heurística é competição + fase + categoria + par de nomes,
     então grafia diferente do mesmo atleta separa a mesma luta. São reportadas as lutas com
     ≠ 6 linhas (3 rounds × 2 atletas), as que têm rounds faltando e os candidatos a fusão:
     dois luta_id da mesma competição + fase + categoria com nomes que casam por similaridade.
Extra — variantes de grafia do mesmo atleta (agrupamento por similaridade), insumo da limpeza.

Saída: docs/auditoria_base.md e o resumo no terminal.
CLI:  python src/auditoria_base.py
"""

from __future__ import annotations

import difflib
from collections import defaultdict
from pathlib import Path

from base_mhds import carregar_base, sem_acento

REPO = Path(__file__).resolve().parent.parent
SAIDA = REPO / "docs" / "auditoria_base.md"
SIMILAR_FUSAO = 0.75   # nomes com essa similaridade ou mais = provavelmente o mesmo atleta
SIMILAR_GRAFIA = 0.84  # mais restrito para juntar grafias do mesmo nome


def _sim(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, sem_acento(a), sem_acento(b)).ratio()


def b1_copiados(base: list[dict]) -> list[tuple[dict, dict]]:
    """Pares (original, cópia) a partir da coluna `duplicata`."""
    por_ref: dict[str, dict] = {}
    for r in base:
        if r.get("duplicata"):
            por_ref[f"{r['competicao']} {r['fase']} {r['atleta']} R{r['round']}"] = r
    pares = []
    for r in base:
        d = r.get("duplicata", "")
        if d.startswith("cópia de: "):
            orig = por_ref.get(d.removeprefix("cópia de: "))
            if orig is not None:
                pares.append((orig, r))
    return pares


def _lutas(base: list[dict]) -> dict[int, list[dict]]:
    g: dict[int, list[dict]] = defaultdict(list)
    for r in base:
        g[r["luta_id"]].append(r)
    return g


def b2_agrupamento(base: list[dict]) -> dict:
    lutas = _lutas(base)
    irregulares, faltando = [], []
    for lid, rs in sorted(lutas.items()):
        atletas = sorted({r["atleta"] for r in rs} | {r["oponente"] for r in rs})
        rounds = sorted({r["round"] for r in rs})
        if len(rs) != 6 or len(atletas) != 2 or rounds != [1, 2, 3]:
            irregulares.append((lid, rs, atletas, rounds))
            if len(rs) < 6:
                faltando.append((lid, rs))
    # candidatos a fusão: mesma competição+fase+categoria, nomes que casam por similaridade
    por_chave: dict[tuple, list[int]] = defaultdict(list)
    for lid, rs in lutas.items():
        por_chave[(rs[0]["competicao"], rs[0]["fase"], rs[0]["categoria"])].append(lid)
    fusoes = []
    for chave, ids in sorted(por_chave.items()):
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = lutas[ids[i]], lutas[ids[j]]
                rounds_a = {r["round"] for r in a}
                rounds_b = {r["round"] for r in b}
                nomes_a = {r["atleta"] for r in a} | {r["oponente"] for r in a}
                nomes_b = {r["atleta"] for r in b} | {r["oponente"] for r in b}
                casamentos = [(x, y, _sim(x, y)) for x in nomes_a for y in nomes_b if _sim(x, y) >= SIMILAR_FUSAO]
                # uma luta partida em dois deixa pelo menos um dos lados com ≠ 6 linhas
                if casamentos and (len(a) != 6 or len(b) != 6):
                    tipo = "rounds se completam" if not (rounds_a & rounds_b) else "rounds repetidos (grafia do nome)"
                    fusoes.append((ids[i], ids[j], sorted(rounds_a), sorted(rounds_b), casamentos, tipo))
    return {"lutas": lutas, "irregulares": irregulares, "faltando": faltando, "fusoes": fusoes}


def variantes_grafia(base: list[dict]) -> list[list[tuple[str, int, set[str]]]]:
    """Nomes que provavelmente são o mesmo atleta escrito de formas diferentes."""
    contagem: dict[str, int] = defaultdict(int)
    pais: dict[str, set[str]] = defaultdict(set)
    for r in base:
        for nome in (r["atleta"], r["oponente"]):
            contagem[nome] += 1
            pais[nome].add(r["pais"] if nome == r["atleta"] else r["pais_oponente"])
    nomes = sorted(contagem)
    unions = {n: n for n in nomes}

    def achar(x: str) -> str:
        while unions[x] != x:
            x = unions[x]
        return x

    for i, a in enumerate(nomes):
        for b in nomes[i + 1:]:
            if _sim(a, b) >= SIMILAR_GRAFIA:
                unions[achar(b)] = achar(a)
    grupos: dict[str, list[str]] = defaultdict(list)
    for n in nomes:
        grupos[achar(n)].append(n)
    saida = []
    for g in grupos.values():
        if len(g) > 1:
            saida.append([(n, contagem[n], pais[n]) for n in sorted(g, key=lambda n: -contagem[n])])
    return sorted(saida, key=lambda g: -sum(c for _, c, _ in g))


def variantes_pais(base: list[dict]) -> tuple[list[list[str]], dict[str, int]]:
    """Grafias diferentes do mesmo país (Cazaquistão/Kazaquistão, USA/Usa/EUA…)."""
    contagem: dict[str, int] = defaultdict(int)
    for r in base:
        contagem[r["pais"]] += 1
        contagem[r["pais_oponente"]] += 1
    nomes = sorted(contagem)
    unions = {n: n for n in nomes}

    def achar(x: str) -> str:
        while unions[x] != x:
            x = unions[x]
        return x

    for i, a in enumerate(nomes):
        for b in nomes[i + 1:]:
            if _sim(a, b) >= SIMILAR_GRAFIA:
                unions[achar(b)] = achar(a)
    grupos: dict[str, list[str]] = defaultdict(list)
    for n in nomes:
        grupos[achar(n)].append(n)
    return (sorted(([n for n in sorted(g, key=lambda n: -contagem[n])] for g in grupos.values() if len(g) > 1),
                   key=lambda g: -sum(contagem[n] for n in g)), contagem)


def gerar(base: list[dict]) -> str:
    pares = b1_copiados(base)
    b2 = b2_agrupamento(base)
    grafias = variantes_grafia(base)
    paises, contagem_pais = variantes_pais(base)
    lutas = b2["lutas"]

    md = ["# Auditoria da base MHdS", "",
          "Gerado por `python src/auditoria_base.py` (B1/B2 de `validacoes_pendentes.md`). "
          f"Base: {len(base)} linhas, {len(lutas)} lutas (`luta_id` heurístico).", ""]

    md += [f"## B1 — rounds copiados: {len(pares)} par(es), {sum(1 for r in base if r.get('duplicata'))} linhas marcadas", "",
           "Coluna `duplicata` no CSV aponta a outra ponta. A direção original → cópia é a ordem na "
           "planilha (não dá para saber qual foi colada em qual). Decisão pendente (B1): excluir, "
           "corrigir na planilha original ou manter marcado.", "",
           "| Original | Cópia | Mesma luta? |", "|---|---|---|"]
    for o, c in pares:
        mesma = "sim" if o["luta_id"] == c["luta_id"] else "**não**"
        md.append(f"| {o['competicao']} · {o['fase']} · {o['categoria']} · {o['atleta']} R{o['round']} "
                  f"| {c['competicao']} · {c['fase']} · {c['categoria']} · {c['atleta']} R{c['round']} | {mesma} |")

    irreg = b2["irregulares"]
    md += ["", f"## B2 — lutas com ≠ 6 linhas ou rounds/atletas fora do esperado: {len(irreg)} de {len(lutas)}", "",
           "| luta_id | Competição · fase · categoria | Linhas | Rounds | Atletas | Problema |",
           "|---|---|---|---|---|---|"]
    for lid, rs, atletas, rounds in irreg:
        problema = []
        if len(rs) != 6:
            problema.append(f"{len(rs)} linhas")
        if len(atletas) != 2:
            problema.append(f"{len(atletas)} nomes")
        if rounds != [1, 2, 3]:
            problema.append("rounds " + ",".join(map(str, rounds)))
        r0 = rs[0]
        md.append(f"| {lid} | {r0['competicao']} · {r0['fase']} · {r0['categoria']} | {len(rs)} "
                  f"| {','.join(map(str, rounds))} | {' / '.join(atletas)} | {'; '.join(problema)} |")

    fus = b2["fusoes"]
    md += ["", f"### Candidatos a fusão (mesma competição + fase + categoria, nomes que casam, lado com ≠ 6 linhas): {len(fus)}", ""]
    if fus:
        md += ["| luta_ids | Rounds | Tipo | Nomes que casam (similaridade) |", "|---|---|---|---|"]
        for a, b, ra, rb, cas, tipo in fus:
            md.append(f"| {a} + {b} | {','.join(map(str, ra))} + {','.join(map(str, rb))} | {tipo} | "
                      + "; ".join(f"{x} ~ {y} ({s:.2f})" for x, y, s in cas) + " |")
    else:
        md.append("Nenhum.")

    md += ["", f"## Grafias provavelmente diferentes do mesmo atleta: {len(grafias)} grupo(s)", "",
           "Similaridade ≥ "
           f"{SIMILAR_GRAFIA:.2f}; serve de insumo para a limpeza (revisão humana).", ""]
    if grafias:
        md += ["| Variantes (linhas na base · país) |", "|---|"]
        for g in grafias:
            md.append("| " + " · ".join(f"{n} ({c} · {'/'.join(sorted(p))})" for n, c, p in g) + " |")
    else:
        md.append("Nenhum.")

    md += ["", f"## Grafias de país: {len(paises)} grupo(s)", "",
           "Mesma regra de similaridade aplicada a `pais` e `pais_oponente`; padronizar ajuda a "
           "agrupar por atleta (o país é um dos sinais de que duas grafias são a mesma pessoa).", ""]
    if paises:
        md += ["| Variantes (linhas na base) |", "|---|"]
        for g in paises:
            md.append("| " + " · ".join(f"{n} ({contagem_pais[n]})" for n in g) + " |")
    else:
        md.append("Nenhum.")

    resumo = (f"B1: {len(pares)} par(es) de cópia · B2: {len(irreg)} lutas irregulares, "
              f"{len(fus)} candidato(s) a fusão · grafias: {len(grafias)} de atleta, {len(paises)} de país")
    md += ["", f"---", f"*Resumo: {resumo}*", ""]
    print(resumo + f" → {SAIDA.relative_to(REPO)}")
    return "\n".join(md)


def main() -> None:
    base = carregar_base()
    if not base:
        raise SystemExit("base não gerada — rode python src/base_mhds.py --xlsx ... antes")
    SAIDA.write_text(gerar(base), encoding="utf-8")


if __name__ == "__main__":
    main()
