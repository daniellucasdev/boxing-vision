"""Golpe que acertou, e onde (cabeça ou tórax), por regras sobre a pose.

Entra a saída do pipeline (eventos.json com os golpes detectados e os cortes de câmera +
serie.npz com os 17 keypoints de cada canto por quadro) e sai, para cada golpe, o DESFECHO:

  cabeca     acertou a cabeça (golpe limpo: a cabeça do oponente recua)
  torax      acertou o tronco acima da cintura (ombros → quadris)
  bloqueado  a luva chegou ao alvo, mas na luva/antebraço do oponente
  errou      a luva não chegou a nenhum alvo
  None       sem desfecho: o vídeo não deixa decidir (motivo: corte, pose, colados, costas,
             longe ou sem_reacao)

"Acerto" = cabeca + torax, no sentido do critério de pontuação olímpico (golpe limpo, sem
bloqueio, em alvo válido). Grava acertos.json na mesma pasta; a E5 (estados.anotar) usa esse
arquivo para a pré-anotação do modo juiz já chegar com o desfecho de cada golpe.

Regras (vídeo 2D, câmera de transmissão), tudo em troncos DO OPONENTE (ombros → quadris),
na ordem em que são aplicadas:
  1. Corte de câmera na janela, ou pose insuficiente (braço do golpe; ombros, quadris ou rosto
     do oponente) → sem desfecho (corte, pose).
  2. CONTATO: o detector marca o golpe no pico de velocidade do punho, antes de o punho chegar.
     Na janela [pico − JANELA_ANTES_S, pico + JANELA_CONTATO_S], o centro da luva (punho +
     LUVA_AVANCO × antebraço) é medido contra dois alvos do oponente:
       cabeça = círculo de raio RAIO_CABECA no centro dos pontos do rosto (nariz, olhos, orelhas);
       tórax  = quadrilátero ombros → quadris sem a faixa dos ombros (o topo desce TORAX_TOPO do
                caminho ombro → quadril: o deltoide não é alvo), com MARGEM_TORAX de folga.
     O quadro de contato é o de menor distância d a um dos alvos; o alvo é o mais perto.
  3. LONGE: d > ALCANCE_MAX → sem desfecho, não "errou". Quase sempre é braço se mexendo que o
     detector contou como golpe (P1); contar como erro derrubaria a precisão por um defeito do
     contador.
  4. d > BLOQUEIO_ALCANCE → errou. A projeção 2D só aproxima as coisas: luva longe do alvo (e da
     guarda, que fica na frente dele) na tela também está longe de verdade, em qualquer ângulo.
  5. Contato aparente (d ≤ BLOQUEIO_ALCANCE) só vale se a profundidade não engana:
       COLADOS: meio dos ombros dos dois a menos de COLADOS_MAX (clinch, troca colada, um atleta
                atrás do outro na linha da câmera) → sem desfecho;
       COSTAS:  um dos dois sem nariz nem olhos visíveis (de costas para a câmera, que olha ao
                longo do eixo da luta; de perfil, nariz ou um olho aparecem) → sem desfecho.
  6. BLOQUEIO, antes do "errou" (o golpe que para na guarda não chega ao alvo): luva a até
     BLOQUEIO_DIST do antebraço ou da luva do oponente, e mais perto deles do que do centro do
     alvo → bloqueado.
  7. d > CONTATO_MAX → errou.
  8. TÓRAX → torax (o tronco não mostra o impacto na pose: não exige reação).
  9. CABEÇA exige REAÇÃO: o nariz do oponente recua, relativo aos ombros dele e na direção do
     golpe, pelo menos REACAO_MIN em até REACAO_S. Em 2D, o punho que passa na frente do rosto
     parece contato; sem reação → sem desfecho (sem_reacao). Golpe limpo = critério de pontuação.

Limitações: "errou" inclui os falsos golpes do detector que chegam a menos de ALCANCE_MAX e as
trocas de identidade (oponente "virando" o árbitro ou um técnico, E3); a % de acerto é um piso.
Só ~1/4 dos golpes recebe desfecho: as contagens absolutas são "acertos visíveis", não o total.

Limiares: valores de partida, sem gabarito (a base MHdS não registra acertos). Conferência
humana pendente: P15 em docs/validacoes_pendentes.md.

CLI:
  python src/acertos.py --resultado outputs/lutas/pan2023_final_92kg_lacruz_x_keno
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from golpes import (BRACO, CORES, L_ELBOW, L_HIP, L_SHOULDER, L_WRIST, R_ELBOW, R_HIP, R_SHOULDER,
                    R_WRIST, _eixo, _meio, _ok, _tronco, carregar, perto_de_corte)

NOSE = 0
ROSTO = (0, 1, 2, 3, 4)  # nariz, olhos, orelhas
FRENTE = (0, 1, 2)       # nariz e olhos: algum visível = de frente ou de perfil (não de costas)
DESFECHOS = ("cabeca", "torax", "bloqueado", "errou")
ACERTOS = ("cabeca", "torax")

JANELA_ANTES_S = 0.05    # o contato pode coincidir com o pico de velocidade
JANELA_CONTATO_S = 0.20  # e vem até 0,2 s depois dele (a ação inteira dura ~0,45 s na base)
LUVA_AVANCO = 0.35       # centro da luva = punho + 0,35 × (punho − cotovelo)
RAIO_CABECA = 0.30       # troncos, em volta do centro dos pontos do rosto
MARGEM_TORAX = 0.10      # troncos de folga em volta do quadrilátero ombros → quadris
TORAX_TOPO = 0.25        # o tórax começa 25% abaixo da linha dos ombros (deltoide não é alvo)
CONTATO_MAX = 0.10       # troncos: luva mais longe que isso dos dois alvos = errou
ALCANCE_MAX = 1.0        # troncos: mais longe que isso = fora de alcance (provável falso golpe)
COLADOS_MAX = 0.7        # troncos entre os meios dos ombros: abaixo disso a profundidade engana
BLOQUEIO_DIST = 0.25     # troncos da luva ao antebraço/luva do oponente
BLOQUEIO_ALCANCE = 0.5   # troncos: a guarda fica na frente do alvo, então a luva bloqueada para antes dele
REACAO_S = 0.15          # tempo depois do contato para a cabeça recuar
REACAO_MIN = 0.08        # troncos que o nariz recua (relativo aos ombros) no sentido do golpe
MIN_QUADROS = 2          # quadros com pose completa na janela para decidir
PARAMS = ("JANELA_ANTES_S", "JANELA_CONTATO_S", "LUVA_AVANCO", "RAIO_CABECA", "MARGEM_TORAX",
          "TORAX_TOPO", "CONTATO_MAX", "ALCANCE_MAX", "COLADOS_MAX", "BLOQUEIO_DIST",
          "BLOQUEIO_ALCANCE", "REACAO_S", "REACAO_MIN", "MIN_QUADROS")


def luva(k: np.ndarray, braco: str) -> np.ndarray | None:
    """Centro estimado da luva (o punho do YOLO fica no começo dela)."""
    _, e, w = BRACO[braco]
    if not _ok(k, e, w):
        return None
    return k[w, :2] + LUVA_AVANCO * (k[w, :2] - k[e, :2])


def de_frente(k: np.ndarray) -> bool:
    """Nariz ou um olho visível: o atleta não está de costas para a câmera."""
    return any(_ok(k, i) for i in FRENTE)


def centro_rosto(k: np.ndarray) -> np.ndarray | None:
    pts = [k[i, :2] for i in ROSTO if _ok(k, i)]
    return np.mean(pts, axis=0) if pts else None


def _dist_segmento(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    ab = b - a
    t = float(np.clip((p - a) @ ab / (ab @ ab + 1e-9), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


def _casco(pts: np.ndarray) -> np.ndarray:
    """Casco convexo (anti-horário) de poucos pontos: o quadrilátero ombros → quadris se cruza
    quando o atleta gira de lado."""
    pts = sorted(map(tuple, pts))

    def cruz(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    baixo, cima = [], []
    for p in pts:
        while len(baixo) >= 2 and cruz(baixo[-2], baixo[-1], p) <= 0:
            baixo.pop()
        baixo.append(p)
    for p in reversed(pts):
        while len(cima) >= 2 and cruz(cima[-2], cima[-1], p) <= 0:
            cima.pop()
        cima.append(p)
    return np.array(baixo[:-1] + cima[:-1])


def dist_poligono(p: np.ndarray, poli: np.ndarray) -> float:
    """Distância de p ao polígono convexo (0 dentro)."""
    n = len(poli)
    if n < 3:
        return min(_dist_segmento(p, poli[i], poli[(i + 1) % n]) for i in range(n)) if n > 1 \
            else float(np.linalg.norm(p - poli[0]))
    dentro = all((poli[(i + 1) % n][0] - poli[i][0]) * (p[1] - poli[i][1])
                 - (poli[(i + 1) % n][1] - poli[i][1]) * (p[0] - poli[i][0]) >= 0 for i in range(n))
    return 0.0 if dentro else min(_dist_segmento(p, poli[i], poli[(i + 1) % n]) for i in range(n))


def tronco_poligono(k: np.ndarray) -> np.ndarray | None:
    """Alvo do tórax: ombros → quadris, com o topo abaixado TORAX_TOPO (sem o deltoide)."""
    if not _ok(k, L_SHOULDER, R_SHOULDER, L_HIP, R_HIP):
        return None
    topo = [k[s, :2] + TORAX_TOPO * (k[h, :2] - k[s, :2]) for s, h in ((L_SHOULDER, L_HIP), (R_SHOULDER, R_HIP))]
    return _casco(np.array([topo[0], topo[1], k[R_HIP, :2], k[L_HIP, :2]]))


def dist_bloqueio(p: np.ndarray, opp: np.ndarray) -> float | None:
    """Distância de p ao antebraço + luva do oponente mais próximo (segmento cotovelo → luva)."""
    ds = []
    for e, w in ((L_ELBOW, L_WRIST), (R_ELBOW, R_WRIST)):
        if _ok(opp, e, w):
            ds.append(_dist_segmento(p, opp[e, :2], opp[w, :2] + LUVA_AVANCO * (opp[w, :2] - opp[e, :2])))
        elif _ok(opp, w):
            ds.append(float(np.linalg.norm(p - opp[w, :2])))
    return min(ds) if ds else None


def desfecho(kps: np.ndarray, k: int, f: int, braco: str, fps: float) -> dict:
    """Desfecho do golpe do canto k com o braço `braco`, pico de velocidade no quadro f (0-based).

    {'desfecho', 'motivo', 'frame_contato' (0-based), 'medidas'}.
    """
    n = len(kps)
    ini, fim = max(0, f - round(JANELA_ANTES_S * fps)), min(n, f + round(JANELA_CONTATO_S * fps) + 1)
    troncos = [t for t in (_tronco(kps[i, 1 - k]) for i in range(ini, fim)) if t is not None]
    if not troncos:
        return {"desfecho": None, "motivo": "pose", "frame_contato": None, "medidas": None}
    t = float(np.median(troncos))
    quadros = []  # (i, d_cabeca, d_torax, luva, centro do rosto, polígono do tronco)
    for i in range(ini, fim):
        a, o = kps[i, k], kps[i, 1 - k]
        if not _ok(a, BRACO[braco][0]):
            continue
        p, cab, poli = luva(a, braco), centro_rosto(o), tronco_poligono(o)
        if p is None or cab is None or poli is None:
            continue
        d_cab = float(np.linalg.norm(p - cab)) / t - RAIO_CABECA
        d_tor = dist_poligono(p, poli) / t - MARGEM_TORAX
        quadros.append((i, d_cab, d_tor, p, cab, poli))
    if len(quadros) < MIN_QUADROS:
        return {"desfecho": None, "motivo": "pose", "frame_contato": None, "medidas": None}

    c, d_cab, d_tor, p, cab, poli = min(quadros, key=lambda q: min(q[1], q[2]))
    alvo = "cabeca" if d_cab <= d_tor else "torax"
    db = dist_bloqueio(p, kps[c, 1 - k])
    a, o = kps[c, k], kps[c, 1 - k]
    sep = (float(np.linalg.norm(_meio(a, L_SHOULDER, R_SHOULDER) - _meio(o, L_SHOULDER, R_SHOULDER))) / t
           if _ok(a, L_SHOULDER, R_SHOULDER) else None)
    m = {"d_cabeca": round(d_cab, 3), "d_torax": round(d_tor, 3),
         "d_bloqueio": round(db / t, 3) if db is not None else None,
         "separacao": None if sep is None else round(sep, 3), "reacao": None}
    d = min(d_cab, d_tor)
    if d > ALCANCE_MAX:
        return {"desfecho": None, "motivo": "longe", "frame_contato": c, "medidas": m}
    # a projeção 2D só aproxima: luva longe do alvo e da guarda na tela também está longe de verdade
    if d > BLOQUEIO_ALCANCE:
        return {"desfecho": "errou", "motivo": None, "frame_contato": c, "medidas": m}
    # contato aparente: só vale se a profundidade não engana
    if sep is not None and sep < COLADOS_MAX:
        return {"desfecho": None, "motivo": "colados", "frame_contato": c, "medidas": m}
    if not (de_frente(a) and de_frente(o)):
        return {"desfecho": None, "motivo": "costas", "frame_contato": c, "medidas": m}
    # antes do "errou": o golpe que para na guarda não chega ao alvo (a luva do oponente está na frente)
    centro_alvo = cab if alvo == "cabeca" else poli.mean(axis=0)
    if db is not None and db / t <= BLOQUEIO_DIST and db < float(np.linalg.norm(p - centro_alvo)):
        return {"desfecho": "bloqueado", "motivo": None, "frame_contato": c, "medidas": m}
    if d > CONTATO_MAX:
        return {"desfecho": "errou", "motivo": None, "frame_contato": c, "medidas": m}
    if alvo == "torax":
        return {"desfecho": "torax", "motivo": None, "frame_contato": c, "medidas": m}

    # cabeça: o nariz recua em relação aos ombros do oponente, no sentido do golpe
    reacao = _reacao(kps, k, c, fps, t)
    m["reacao"] = None if reacao is None else round(reacao, 3)
    if reacao is None:
        return {"desfecho": None, "motivo": "pose", "frame_contato": c, "medidas": m}
    if reacao >= REACAO_MIN:
        return {"desfecho": "cabeca", "motivo": None, "frame_contato": c, "medidas": m}
    return {"desfecho": None, "motivo": "sem_reacao", "frame_contato": c, "medidas": m}


def _reacao(kps: np.ndarray, k: int, c: int, fps: float, t: float) -> float | None:
    """Maior recuo do nariz do oponente (troncos) entre c e c + REACAO_S, no eixo do golpe."""
    o0 = kps[c, 1 - k]
    u = _eixo(kps[c, k], o0)
    if u is None or not _ok(o0, NOSE, L_SHOULDER, R_SHOULDER):
        return None
    r0 = o0[NOSE, :2] - _meio(o0, L_SHOULDER, R_SHOULDER)
    recuos = []
    for j in range(c + 1, min(len(kps), c + round(REACAO_S * fps) + 1)):
        o = kps[j, 1 - k]
        if _ok(o, NOSE, L_SHOULDER, R_SHOULDER):
            r = o[NOSE, :2] - _meio(o, L_SHOULDER, R_SHOULDER)
            recuos.append(float((r - r0) @ u) / t)
    return max(recuos) if recuos else None


def classificar(out_dir) -> list[dict]:
    """Golpes do eventos.json com o desfecho e as medidas usadas."""
    kps, fps, eventos, cortes = carregar(out_dir)
    janela = round((JANELA_CONTATO_S + REACAO_S) * fps)
    out = []
    for e in eventos:
        k, f = CORES.index(e["boxer"]), int(e["frame"]) - 1
        if not 0 <= f < len(kps):
            continue
        if perto_de_corte(cortes, e["frame"], janela):
            r = {"desfecho": None, "motivo": "corte", "frame_contato": None, "medidas": None}
        else:
            r = desfecho(kps, k, f, e["braco"], fps)
        if r["frame_contato"] is not None:
            r["frame_contato"] += 1  # 1-based, como o frame do evento
        out.append({"frame": int(e["frame"]), "boxer": e["boxer"], "braco": e["braco"], **r})
    return out


def resumo(golpes: list[dict]) -> dict:
    por = {}
    for c in CORES:
        gs = [x for x in golpes if x["boxer"] == c]
        d = Counter(x["desfecho"] for x in gs)
        avaliados = sum(d[x] for x in DESFECHOS)
        acertos = sum(d[x] for x in ACERTOS)
        por[c] = {"golpes": len(gs), **{x: d[x] for x in DESFECHOS},
                  "sem_desfecho": dict(Counter(x["motivo"] for x in gs if x["desfecho"] is None)),
                  "pct_acerto": round(100 * acertos / avaliados, 1) if avaliados else None}
    return por


def main() -> None:
    ap = argparse.ArgumentParser(description="desfecho do golpe (cabeça, tórax, bloqueado, errou) → acertos.json")
    ap.add_argument("--resultado", default="outputs", help="pasta com eventos.json e serie.npz")
    args = ap.parse_args()
    golpes = classificar(args.resultado)
    destino = Path(args.resultado) / "acertos.json"
    params = {k: globals()[k] for k in PARAMS}
    destino.write_text(json.dumps({"params": params, "golpes": golpes}, ensure_ascii=False, indent=1))
    for c, r in resumo(golpes).items():
        sem = sum(r["sem_desfecho"].values())
        print(f"{c:8s} {r['golpes']} golpes · cabeça {r['cabeca']} · tórax {r['torax']} · "
              f"bloqueado {r['bloqueado']} · errou {r['errou']} · sem desfecho {sem} {r['sem_desfecho']} · "
              f"acerto {r['pct_acerto']}%")
    print(f"→ {destino}")


if __name__ == "__main__":
    main()
