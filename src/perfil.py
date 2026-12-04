"""E7 — perfil do lutador a partir das anotações v2.0 (docs/plano_v2.md §5).

Entrada: anotações do modo juiz (data/anotacoes/*.json), 1 documento por atleta × round —
as feitas à mão ou as pré-anotações da E5. Cada vira uma linha da planilha v2.0 (anotacao.resumir)
e daí saem as métricas, por round e na média do atleta:

  pace          ataques/min, golpes/min, % do tempo em cada estado
  explosividade golpes/s em ataque, golpes e duração por sequência, trabalho:descanso
  mobilidade    % lateral do deslocamento, preferência esquerda/direita, frente/trás
  pressão       fração do deslocamento para frente
  engano        fintas por ação de ataque
  repertório    jab / direto / cruzado / gancho, uso da mão de trás
  defesa        ações defensivas por golpe próprio, bloqueio × esquiva × guarda, defesa por golpe recebido
  desfecho      pct_acerto (quando há golpes com desfecho)
  contragolpe   fração de sequências de ataque que começam logo após uma defesa (das marcas)
  fadiga        variação do nº de ataques do R1 ao R3

Cada métrica que a base MHdS também tem ganha um **percentil** dentro de sexo + categoria
(cópias marcadas pela auditoria e rounds fora de 175–185 s ficam fora da referência). As que a
base não tem (direção, tipo de golpe, finta…) aparecem sem percentil — o plano já prevê isso.

Os **rótulos de estilo** (explosivo, volume, pressão, móvel, contragolpeador) são regras sobre
percentis, ponto de partida para discutir com o orientador; cada rótulo sai com a evidência.

O Claude (src/relatorio_perfil.py) só interpreta este JSON — nunca participa da medição.

CLI:
  python src/perfil.py                     # todos os atletas com anotação → outputs/perfis/<slug>.json
                                           # + resumo em docs/perfis.md
"""

from __future__ import annotations

import json
import re
import statistics
from collections import defaultdict
from pathlib import Path

import anotacao
from base_mhds import carregar_base, sem_acento

REPO = Path(__file__).resolve().parent.parent
ANOTACOES = REPO / "data" / "anotacoes"
SAIDA = REPO / "outputs" / "perfis"
RESUMO = REPO / "docs" / "perfis.md"
JANELA_CONTRAGOLPE_S = 1.0   # ataque que começa até 1 s após o fim de uma defesa


# ---------- métricas de uma linha da planilha v2.0 ----------

def _div(a, b):
    return round(a / b, 3) if b else None


def metricas_linha(r: dict) -> dict:
    """Métricas §5 de uma linha (atleta × round) da planilha v2.0."""
    t_total = r["t_total"] or 0
    t_desl = r["t_deslocamento"] or 0
    lat = (r.get("t_desl_esq") or 0) + (r.get("t_desl_dir") or 0)
    sag = (r.get("t_desl_frente") or 0) + (r.get("t_desl_tras") or 0)
    n_seq = r.get("n_sequencias_ataque") or 0
    n_golpes = r.get("n_golpes") or 0
    n_def = r.get("n_defesa") or 0
    t_pausa = r.get("t_pausa") or 0
    m = {
        # pace
        "ataques_por_min": _div(60 * r["n_ataque"], t_total),
        "golpes_por_min": _div(60 * n_golpes, t_total),
        "n_ataque": r["n_ataque"],
        "n_defesa": r["n_defesa"],
        "n_deslocamento": r["n_deslocamento"],
        "n_pausa": r["n_pausa"],
        "pct_tempo_deslocamento": _div(100 * t_desl, t_total),
        "pct_tempo_ataque": _div(100 * r["t_ataque"], t_total),
        "pct_tempo_defesa": _div(100 * r["t_defesa"], t_total),
        "pct_tempo_pausa": _div(100 * t_pausa, t_total),
        "t_deslocamento": r["t_deslocamento"], "t_ataque": r["t_ataque"],
        "t_defesa": r["t_defesa"], "t_pausa": r["t_pausa"],
        # explosividade
        "golpes_por_s_ataque": _div(r["n_ataque"], r["t_ataque"]),
        "golpes_por_sequencia": _div(r["n_ataque"], n_seq),
        "duracao_sequencia_s": _div(r["t_ataque"], n_seq),
        "razao_trabalho_descanso": _div(r["t_ataque"], t_pausa),
        # mobilidade e pressão (sem percentil: a base não tem direção)
        "pct_desl_lateral": _div(100 * lat, t_desl) if (lat or sag) else None,
        "pct_desl_com_direcao": _div(100 * (lat + sag), t_desl),  # quanto do deslocamento tem direção (E5 não marca)
        "pref_esq_dir": _div((r.get("t_desl_dir") or 0) - (r.get("t_desl_esq") or 0), lat) if lat else None,
        "pref_frente_tras": _div((r.get("t_desl_frente") or 0) - (r.get("t_desl_tras") or 0), sag) if sag else None,
        "pct_desl_frente": _div(100 * (r.get("t_desl_frente") or 0), sag) if sag else None,
        # engano e repertório (sem percentil)
        "fintas_por_ataque": _div(r.get("n_fintas") or 0, r["n_ataque"]),
        "frac_jab": _div(r.get("n_jab") or 0, n_golpes),
        "frac_direto": _div(r.get("n_direto") or 0, n_golpes),
        "frac_cruzado": _div(r.get("n_cruzado") or 0, n_golpes),
        "frac_gancho": _div(r.get("n_gancho") or 0, n_golpes),
        "frac_mao_tras": _div((r.get("n_direto") or 0) + (r.get("n_cruzado_tras") or 0)
                              + (r.get("n_gancho_tras") or 0), n_golpes),
        "golpes_com_tipo": _div(n_golpes - (r.get("n_golpe_sem_tipo") or 0), n_golpes),
        # defesa e desfecho
        "defesa_por_ataque": _div(n_def, r["n_ataque"]),
        "frac_bloqueio": _div(r.get("n_bloqueios") or 0, n_def),
        "frac_esquiva": _div(r.get("n_esquivas") or 0, n_def),
        "frac_guarda": _div(r.get("n_guarda") or 0, n_def),
        "pct_acerto": r.get("pct_acerto"),
    }
    return m


# métricas que a base também tem (e como se calculam numa linha da base)
def metricas_base(b: dict) -> dict:
    r = {**b, "n_pausa": b["n_pausa_v2"], "t_pausa": b["t_pausa_v2"]}
    return metricas_linha(r)


COMPARAVEIS_BASE = (
    "ataques_por_min", "n_ataque", "n_defesa", "n_deslocamento", "n_pausa",
    "pct_tempo_deslocamento", "pct_tempo_ataque", "pct_tempo_defesa", "pct_tempo_pausa",
    "golpes_por_s_ataque", "razao_trabalho_descanso",
)


def percentil(valor, valores: list[float]) -> int | None:
    """Posição do valor dentro da referência (0 = menor, 100 = maior)."""
    if valor is None or not valores:
        return None
    return round(100 * sum(1 for v in valores if v <= valor) / len(valores))


# ---------- métricas que vêm das marcas, não da linha ----------

def fracao_contragolpe(doc: dict) -> float | None:
    """Fração das sequências de ataque que começam até JANELA_CONTRAGOLPE_S após uma defesa."""
    segs, _ = anotacao.segmentos(doc["marcas"])
    segs = [s for s in segs if s["estado"] != anotacao.FORA]
    ataques = [i for i, s in enumerate(segs) if s["estado"] == "ataque"]
    if not ataques:
        return None
    contador = 0
    for i in ataques:
        if i == 0 or segs[i - 1]["estado"] == "ataque":
            continue  # mesma sequência: só o primeiro trecho conta
        ant = segs[i - 1]
        if ant["estado"] == "defesa" and segs[i]["ini"] - ant["fim"] <= JANELA_CONTRAGOLPE_S:
            contador += 1
    return round(contador / len(ataques), 3)


# ---------- montagem do perfil ----------

def _media(valores: list):
    v = [x for x in valores if x is not None]
    return round(statistics.mean(v), 3) if v else None


def slug(nome: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", sem_acento(nome)).strip("_") or "atleta"


def carregar_anotacoes(pasta: Path = ANOTACOES) -> list[dict]:
    docs = []
    for p in sorted(pasta.glob("*.json")):
        try:
            docs.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    return docs


def _referencia(base: list[dict], meta: dict) -> list[dict]:
    ref = [b for b in base if b["sexo"] == meta.get("sexo") and b["categoria"] == meta.get("categoria")]
    if not ref:  # categoria com grafia diferente: só o sexo
        ref = [b for b in base if b["sexo"] == meta.get("sexo")]
    return [b for b in ref if not b.get("duplicata") and 175 <= b["t_total"] <= 185]


def rótulos(perfil: dict) -> list[dict]:
    """Regras sobre percentis (plano §5). Cada rótulo sai com a evidência que o acionou."""
    pct = perfil["percentis"]
    med = perfil["medias"]

    def p(k):
        return pct.get(k)

    out = []
    if p("golpes_por_s_ataque") is not None and p("golpes_por_s_ataque") >= 70 \
            and p("n_deslocamento") is not None and p("n_deslocamento") <= 50:
        out.append({"rotulo": "explosivo", "evidencia": {
            "golpes_por_s_ataque": med["golpes_por_s_ataque"], "percentil_golpes_por_s": p("golpes_por_s_ataque"),
            "percentil_n_deslocamento": p("n_deslocamento")}})
    if p("ataques_por_min") is not None and p("ataques_por_min") >= 70 \
            and med["duracao_sequencia_s"] and med["duracao_sequencia_s"] >= 3.0:
        out.append({"rotulo": "volume", "evidencia": {
            "ataques_por_min": med["ataques_por_min"], "percentil": p("ataques_por_min"),
            "duracao_sequencia_s": med["duracao_sequencia_s"]}})
    if med["pct_desl_frente"] is not None and med["pct_desl_frente"] >= 55:
        out.append({"rotulo": "pressão", "evidencia": {"pct_desl_frente": med["pct_desl_frente"]}})
    if p("t_deslocamento") is not None and p("t_deslocamento") >= 70 \
            and med["pct_desl_lateral"] is not None and med["pct_desl_lateral"] >= 50:
        out.append({"rotulo": "móvel", "evidencia": {
            "percentil_t_deslocamento": p("t_deslocamento"), "pct_desl_lateral": med["pct_desl_lateral"]}})
    if med["fracao_contragolpe"] is not None and med["fracao_contragolpe"] >= 0.30:
        out.append({"rotulo": "contragolpeador", "evidencia": {"fracao_contragolpe": med["fracao_contragolpe"]}})
    return out


def perfil_atleta(docs: list[dict], base: list[dict], golpes_do_oponente: dict[int, int] | None = None) -> dict:
    """docs = anotações de UM atleta (vários rounds). golpes_do_oponente: round → n_golpes do oponente."""
    meta = docs[0]["meta"]
    rounds = []
    for d in sorted(docs, key=lambda d: int(d["meta"].get("round") or 0)):
        r = anotacao.resumir(d)
        m = metricas_linha(r)
        m["fracao_contragolpe"] = fracao_contragolpe(d)
        rnd = int(d["meta"].get("round") or 0)
        if golpes_do_oponente and golpes_do_oponente.get(rnd):
            m["defesa_por_golpe_recebido"] = _div(r["n_defesa"], golpes_do_oponente[rnd])
        rounds.append({"round": rnd, "metricas": m, "avisos": r["avisos"], "aberto": r["aberto"]})

    chaves = [k for k in rounds[0]["metricas"] if k != "pct_acerto"]
    medias = {k: _media([rd["metricas"].get(k) for rd in rounds]) for k in chaves}
    acertos = [rd["metricas"]["pct_acerto"] for rd in rounds if rd["metricas"]["pct_acerto"] is not None]
    medias["pct_acerto"] = round(statistics.mean(acertos), 1) if acertos else None

    ref = _referencia(base, meta)
    pool = {k: [] for k in COMPARAVEIS_BASE}
    for b in ref:
        mb = metricas_base(b)
        for k in COMPARAVEIS_BASE:
            if mb.get(k) is not None:
                pool[k].append(mb[k])
    percentis = {k: percentil(medias.get(k), pool[k]) for k in COMPARAVEIS_BASE}

    n_r1 = next((rd["metricas"]["n_ataque"] for rd in rounds if rd["round"] == 1), None)
    n_r3 = next((rd["metricas"]["n_ataque"] for rd in rounds if rd["round"] == 3), None)
    fadiga = _div(100 * (n_r3 - n_r1), n_r1) if (n_r1 and n_r3 is not None) else None

    perfil = {
        "atleta": meta.get("atleta"), "pais": meta.get("pais"), "sexo": meta.get("sexo"),
        "categoria": meta.get("categoria"), "competicao": meta.get("competicao"),
        "lutas": sorted({f"{meta.get('competicao')} · {meta.get('fase')} · vs {d['meta'].get('oponente')}" for d in docs}),
        "n_rounds": len(rounds),
        "referencia": {"sexo": meta.get("sexo"), "categoria": meta.get("categoria"), "n_rounds_base": len(ref)},
        "rounds": rounds, "medias": medias, "percentis": percentis,
        "fadiga_r1_r3_pct": fadiga,
        "rotulos": [], "fonte": "pré-anotação E5" if all(
            (d["meta"].get("anotador") or "").lower().startswith(("auto", "e5", "frami")) for d in docs) else "anotação",
    }
    perfil["rotulos"] = rótulos(perfil)
    return perfil


def montar_perfis(docs: list[dict], base: list[dict]) -> list[dict]:
    por_atleta: dict[tuple, list[dict]] = defaultdict(list)
    for d in docs:
        if d["meta"].get("atleta"):
            por_atleta[(d["meta"].get("competicao"), d["meta"].get("atleta"))].append(d)
    # golpes do oponente no mesmo vídeo × round, para "defesa por golpe recebido"
    por_video_round: dict[tuple, dict] = {}
    for d in docs:
        por_video_round[(d["video"], d["meta"].get("round"), d["meta"].get("atleta"))] = d
    perfis = []
    for (comp, atleta), ds in sorted(por_atleta.items()):
        opon = {}
        for d in ds:
            m = d["meta"]
            o = por_video_round.get((d["video"], m.get("round"), m.get("oponente")))
            if o is not None:
                opon[int(m.get("round") or 0)] = anotacao.resumir(o)["n_golpes"]
        perfis.append(perfil_atleta(ds, base, opon or None))
    return perfis


# ---------- saídas ----------

def _fmt(v, casas=2, suf=""):
    return "—" if v is None else f"{v:.{casas}f}{suf}"


def resumo_markdown(perfis: list[dict]) -> str:
    md = ["# Perfis de estilo (E7)", "",
          "Gerado por `python src/perfil.py` a partir das anotações em `data/anotacoes/` ("
          "1 linha por atleta × round). Percentis contra a base MHdS dentro de sexo + categoria, "
          "sem as cópias marcadas pela auditoria e sem rounds fora de 175–185 s. Rótulos são regras "
          "sobre percentis — ponto de partida, não veredito.", ""]
    for p in perfis:
        m, pc = p["medias"], p["percentis"]
        md += [f"## {p['atleta']} ({p['pais']}) — {p['categoria']}, {p['competicao']}", "",
               f"{p['n_rounds']} round(s) · fonte: {p['fonte']} · referência: {p['referencia']['n_rounds_base']} "
               f"rounds da base ({p['referencia']['sexo']} {p['referencia']['categoria']})", "",
               "| Dimensão | Métrica | Média | Percentil |", "|---|---|---|---|"]
        dims = [("Pace", "ataques_por_min", "ataques/min"), ("Pace", "golpes_por_min", "golpes/min"),
                ("Pace", "pct_tempo_deslocamento", "% tempo deslocamento"), ("Pace", "pct_tempo_ataque", "% tempo ataque"),
                ("Pace", "pct_tempo_defesa", "% tempo defesa"), ("Pace", "pct_tempo_pausa", "% tempo pausa"),
                ("Explosividade", "golpes_por_s_ataque", "golpes/s em ataque"), ("Explosividade", "golpes_por_sequencia", "golpes por sequência"),
                ("Explosividade", "duracao_sequencia_s", "duração da sequência (s)"), ("Explosividade", "razao_trabalho_descanso", "trabalho:descanso"),
                ("Mobilidade", "pct_desl_com_direcao", "% do deslocamento com direção"), ("Mobilidade", "pct_desl_lateral", "% lateral do deslocamento"), ("Mobilidade", "pref_esq_dir", "preferência dir(+)/esq(−)"),
                ("Pressão", "pct_desl_frente", "% do deslocamento p/ frente"), ("Pressão", "pref_frente_tras", "frente(+)/trás(−)"),
                ("Engano", "fintas_por_ataque", "fintas por ataque"),
                ("Repertório", "frac_jab", "jab"), ("Repertório", "frac_direto", "direto"), ("Repertório", "frac_cruzado", "cruzado"),
                ("Repertório", "frac_gancho", "gancho"), ("Repertório", "frac_mao_tras", "mão de trás"), ("Repertório", "golpes_com_tipo", "golpes com tipo"),
                ("Defesa", "defesa_por_ataque", "defesas por ataque próprio"), ("Defesa", "defesa_por_golpe_recebido", "defesas por golpe recebido"),
                ("Defesa", "frac_bloqueio", "bloqueio"), ("Defesa", "frac_esquiva", "esquiva"), ("Defesa", "frac_guarda", "guarda"),
                ("Desfecho", "pct_acerto", "% acerto (golpes com desfecho)"),
                ("Contragolpe", "fracao_contragolpe", "ataques logo após defesa")]
        for dim, k, nome in dims:
            v = m.get(k)
            pctl = pc.get(k)
            md.append(f"| {dim} | {nome} | {_fmt(v, 1 if k in ('pct_acerto', 'n_ataque') else 2)} | "
                      f"{'p' + str(pctl) if pctl is not None else 'sem referência'} |")
        rot = ", ".join(r["rotulo"] for r in p["rotulos"]) or "nenhum rótulo acionou"
        md += ["", f"**Rótulos:** {rot}.", ""]
        if p["rotulos"]:
            md.append("Evidência: " + "; ".join(
                f"{r['rotulo']} ← " + ", ".join(f"{k}={v}" for k, v in r["evidencia"].items()) for r in p["rotulos"]) + ".")
            md.append("")
        if p["fadiga_r1_r3_pct"] is not None:
            md.append(f"**Fadiga R1→R3:** ataques {p['fadiga_r1_r3_pct']:+.0f}% (base: ~−7%).")
            md.append("")
    return "\n".join(md)


def main() -> None:
    docs = carregar_anotacoes()
    if not docs:
        raise SystemExit("nenhuma anotação em data/anotacoes/")
    base = carregar_base()
    perfis = montar_perfis(docs, base)
    SAIDA.mkdir(parents=True, exist_ok=True)
    for p in perfis:
        (SAIDA / f"{slug(p['atleta'])}.json").write_text(
            json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
        rot = ", ".join(r["rotulo"] for r in p["rotulos"]) or "—"
        m = p["medias"]
        print(f"{p['atleta']:<16} {p['n_rounds']} rounds | {m['ataques_por_min']}/min · "
              f"{m['golpes_por_s_ataque']}/s em ataque (p{p['percentis']['golpes_por_s_ataque']}) · "
              f"lateral {m['pct_desl_lateral']}% · rótulos: {rot}")
    RESUMO.write_text(resumo_markdown(perfis), encoding="utf-8")
    print(f"perfis em {SAIDA.relative_to(REPO)}/ · resumo em {RESUMO.relative_to(REPO)}")


if __name__ == "__main__":
    main()
