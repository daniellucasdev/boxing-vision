"""Interface web do Frami 2.0.

Páginas:
  /       Início — luta pré-analisada (outputs/eventos.json + annotated.mp4), anotações em
          andamento, vídeos disponíveis e análise sob demanda de clipes (job em background
          com barra de progresso).
  /juiz   Modo juiz (E1) — anotação temporal de 1 atleta × 1 round, a 0,125× como na v1.0;
          gera a linha da planilha v2.0 e compara com a base MHdS (data/referencia/).
  /golpes Revisão rápida de golpes — cada golpe detectado em laço de ~1 s; o revisor dá o tipo
          (jab, direto, cruzado, gancho + mão), finta ou "não é golpe". Gera o gabarito do
          tipo de golpe e da precisão do contador (data/golpes_revisados/).

Rodar:
  source .venv/bin/activate
  python src/webapp.py            # http://127.0.0.1:5000
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

import cv2
from flask import Flask, Response, abort, jsonify, request, render_template, send_file, send_from_directory
from werkzeug.exceptions import HTTPException
from werkzeug.security import safe_join
from werkzeug.utils import secure_filename

import anotacao
import golpes as golpes_mod
import lutas as lutas_mod
import roadmap
import youtube
from base_mhds import carregar_base, sem_acento

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "outputs"
JOBS = OUT / "jobs"
UPLOADS = JOBS / "uploads"
DATA = REPO / "data"
THUMBS = OUT / "thumbs"         # miniaturas JPEG dos cards (cache; refeitas se o vídeo mudar)
THUMB_LARGURA = 480
LUTAS = DATA / "lutas"         # vídeos de lutas completas (upload do modo juiz)
ANOTACOES = DATA / "anotacoes"  # 1 JSON por anotação (atleta × round)
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm")
MAX_UPLOAD_MB = 2048            # luta completa em boa resolução passa de 300 MB
ID_RE = re.compile(r"[0-9a-f]{32}")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024
app.json.ensure_ascii = False


def _load_preset() -> dict | None:
    result = OUT / "eventos.json"
    if not result.exists():
        return None
    try:
        payload = json.loads(result.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    # normaliza schema legado (CLI antigo não gravava total/duracao_s/por_minuto)
    frames = payload.get("frames") or 0
    fps = payload.get("fps") or 25.0
    slots = payload.get("slots", [])
    payload.setdefault("total", sum(s.get("golpes_total", 0) for s in slots))
    payload.setdefault("duracao_s", round(frames / fps, 1) if fps else 0)
    minutes = frames / fps / 60 if fps else 0
    payload.setdefault(
        "por_minuto", round(payload["total"] / minutes, 1) if minutes > 0 else 0.0)
    for s in slots:
        s.setdefault("cobertura_pct", round(100 * s.get("frames", 0) / max(frames, 1)))
        s.setdefault("golpes_total", s.get("golpes_L", 0) + s.get("golpes_R", 0))
    payload["eventos"] = sorted(payload.get("eventos", []), key=lambda e: e.get("frame", 0))
    vid = OUT / "annotated.mp4"
    payload["video_url"] = None
    payload["video_em_processamento"] = False
    if vid.exists():
        cap = cv2.VideoCapture(str(vid))
        ok = cap.isOpened() and cap.get(cv2.CAP_PROP_FRAME_COUNT) > 0
        cap.release()
        if ok:
            payload["video_url"] = "/media/annotated.mp4"
        else:
            payload["video_em_processamento"] = True  # job reescrevendo o arquivo
    payload["titulo"] = Path(payload.get("video", "?")).name
    # fundo do destaque: o vídeo original (sem caixas/esqueletos) se estiver em data/
    original = DATA / payload["titulo"]
    payload["video_original_url"] = (
        f"/media/data/{payload['titulo']}" if original.is_file() and _toca_no_navegador(original) else None)
    return payload


@app.errorhandler(HTTPException)
def _erro_http(exc: HTTPException):
    if request.path.startswith("/api/"):
        return jsonify(error=exc.description), exc.code
    return exc


def _codec(path: Path) -> str:
    cap = cv2.VideoCapture(str(path))
    cc = int(cap.get(cv2.CAP_PROP_FOURCC))
    cap.release()
    return "".join(chr((cc >> 8 * i) & 0xFF) for i in range(4)).strip().lower()


def _toca_no_navegador(path: Path) -> bool:
    return _codec(path) not in ("fmp4", "mp4v", "xvid", "divx")


def _listar_videos() -> list[dict]:
    """Vídeos em data/ e data/lutas/. MPEG-4 Part 2 (FMP4/mp4v) não toca em navegador."""
    videos = []
    for pasta in (LUTAS, DATA):
        if not pasta.exists():
            continue
        for p in sorted(pasta.iterdir()):
            if p.suffix.lower() in VIDEO_EXT and p.is_file():
                rel = p.relative_to(DATA).as_posix()
                videos.append({
                    "nome": rel, "url": f"/media/data/{rel}",
                    "mb": round(p.stat().st_size / 1e6, 1), "codec": _codec(p),
                    "toca_no_navegador": _toca_no_navegador(p),
                })
    return videos


def _caminho_anotacao(aid: str) -> Path:
    if not ID_RE.fullmatch(aid):
        abort(400, "id inválido")
    return ANOTACOES / f"{aid}.json"


def _ler_anotacao(aid: str) -> dict:
    p = _caminho_anotacao(aid)
    if not p.exists():
        abort(404, "anotação não encontrada")
    return json.loads(p.read_text(encoding="utf-8"))


def _gravar_anotacao(doc: dict) -> None:
    ANOTACOES.mkdir(parents=True, exist_ok=True)
    p = _caminho_anotacao(doc["id"])
    tmp = p.with_suffix(".partial")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)  # atômico: autosave nunca deixa JSON pela metade


def _linha_base(chave: str) -> dict | None:
    if not chave:
        return None
    return next((r for r in carregar_base() if r["chave"] == chave), None)


def _com_resumo(doc: dict) -> dict:
    resumo = anotacao.resumir(doc)
    base = _linha_base(doc["meta"].get("base_chave", ""))
    return {**doc, "resumo": resumo, "base": base, "comparacao": anotacao.comparar(resumo, base)}


def _listar_anotacoes() -> list[dict]:
    if not ANOTACOES.exists():
        return []
    docs = []
    for p in ANOTACOES.glob("*.json"):
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        r = anotacao.resumir(doc)
        docs.append({"id": doc["id"], "meta": doc["meta"], "video": doc["video"],
                     "atualizado_em": doc.get("atualizado_em", ""), "n_marcas": len(doc["marcas"]),
                     "t_total": r["t_total"], "aberto": r["aberto"]})
    return sorted(docs, key=lambda d: d["atualizado_em"], reverse=True)


def _csv(texto: str, nome: str) -> Response:
    # BOM: o Excel abre UTF-8 com acentos corretos
    return Response("﻿" + texto, mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@app.get("/")
def index():
    preset = _load_preset()
    anotacoes = _listar_anotacoes()
    if preset:
        # se alguém já anotou esse vídeo no modo juiz, o destaque ganha o nome da luta
        meta = next((a["meta"] for a in anotacoes
                     if a["video"] == preset["titulo"] and a["meta"].get("oponente")), None)
        if meta:
            preset["luta"] = f"{meta['atleta']} × {meta['oponente']}"
            preset["luta_onde"] = " · ".join(x for x in (meta["competicao"], meta["fase"], meta["categoria"]) if x)
    return render_template("index.html", preset=preset, pagina="inicio",
                           videos=_listar_videos(), anotacoes=anotacoes)


# radar do modo juiz: cada eixo tem o próprio teto, o p95 do tempo daquele estado nos rounds da
# base MHdS (a pausa da v2.0 inclui o clinch). Sem a base, o teto sai dos dois atletas do round.
CAMPOS_RADAR = {"deslocamento": "t_deslocamento", "ataque": "t_ataque",
                "defesa": "t_defesa", "pausa": "t_pausa_v2"}


def _tetos_radar() -> dict | None:
    base = carregar_base()
    if not base:
        return None
    tetos = {}
    for estado, campo in CAMPOS_RADAR.items():
        v = sorted(r[campo] for r in base)
        tetos[estado] = v[round(0.95 * (len(v) - 1))]
    return {"tetos": tetos, "n_rounds": len(base)}


@app.get("/juiz")
def juiz():
    return render_template("juiz.html", pagina="juiz", tem_base=bool(carregar_base()),
                           tetos_radar=_tetos_radar())


@app.get("/golpes")
def pagina_golpes():
    return render_template("golpes.html", pagina="golpes")


@app.get("/roadmap")
def pagina_roadmap():
    return render_template("roadmap.html", pagina="roadmap", nos=roadmap.NOS, LANES=roadmap.LANES)


def _luta_processada(nome: str) -> dict:
    luta = lutas_mod.por_nome(nome)
    if luta is None or not (REPO / lutas_mod.pasta(luta) / "golpes.json").exists():
        abort(404, "luta sem golpes classificados (rode src/golpes.py)")
    return luta


@app.get("/api/golpes")
def api_golpes_lutas():
    out = []
    for luta in lutas_mod.LUTAS:
        arq = REPO / lutas_mod.pasta(luta) / "golpes.json"
        if arq.exists():
            out.append({"nome": luta["nome"], "luta_id": luta["luta_id"],
                        "revisados": len(golpes_mod.ler_revisao(luta["nome"])["rotulos"])})
    return jsonify(out)


@app.get("/api/golpes/<nome>")
def api_golpes(nome: str):
    import numpy as np
    luta = _luta_processada(nome)
    pasta = REPO / lutas_mod.pasta(luta)
    z = np.load(pasta / "serie.npz")
    fps, caixas = float(z["fps"]), z["caixa"]
    atletas = {r["cor"]: r["atleta"] for r in carregar_base() if str(r["luta_id"]) == luta["luta_id"]}
    rev = golpes_mod.ler_revisao(nome)["rotulos"]
    lista = []
    for g in json.loads((pasta / "golpes.json").read_text())["golpes"]:
        t = (int(g["frame"]) - 1) / fps
        rnd = lutas_mod.round_de(luta, t)
        if rnd is None:  # apresentação, intervalo, replay: fora do gabarito
            continue
        k = golpes_mod.CORES.index(g["boxer"])
        cx = caixas[int(g["frame"]) - 1, k]
        gid = golpes_mod.golpe_id(g)
        lista.append({"id": gid, "t": round(t, 3), "round": rnd, "cor": g["boxer"],
                      "atleta": atletas.get(g["boxer"], ""), "braco": g["braco"], "guarda": g["guarda"],
                      "auto": golpes_mod.rotulo_auto(g),
                      "caixa": None if not np.isfinite(cx).all() else [round(float(v), 1) for v in cx],
                      "revisao": (rev.get(gid) or {}).get("rotulo")})
    return jsonify({"nome": nome, "video": lutas_mod.video(luta), "fps": fps,
                    "rotulos": list(golpes_mod.ROTULOS), "golpes": lista})


@app.put("/api/golpes/<nome>/<gid>")
def api_rotular_golpe(nome: str, gid: str):
    _luta_processada(nome)
    if not re.fullmatch(r"[VA]\d+[LR]", gid):
        abort(400, "id de golpe inválido")
    rotulo = (request.get_json(force=True, silent=True) or {}).get("rotulo")
    try:
        rev = golpes_mod.gravar_rotulo(nome, gid, rotulo, datetime.now().isoformat(timespec="seconds"))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    return jsonify({"id": gid, "rotulo": rotulo, "revisados": len(rev["rotulos"])})


@app.get("/api/videos")
def api_videos():
    return jsonify(_listar_videos())


@app.post("/api/videos")
def api_upload_video():
    file = request.files.get("video")
    if file is None or file.filename == "":
        return jsonify(error="envie um arquivo de vídeo (campo 'video')"), 400
    nome = secure_filename(file.filename)
    if not nome.lower().endswith(VIDEO_EXT):
        return jsonify(error="formato não suportado — use mp4/mov/m4v/webm"), 400
    LUTAS.mkdir(parents=True, exist_ok=True)
    destino = LUTAS / nome
    if destino.exists():
        destino = LUTAS / f"{destino.stem}_{uuid.uuid4().hex[:6]}{destino.suffix}"
    file.save(destino)
    return jsonify(next(v for v in _listar_videos() if v["nome"] == destino.relative_to(DATA).as_posix())), 201


# downloads do YouTube: 1 job por ID de vídeo (outputs/jobs/youtube/<id>/), em subprocesso
YT_JOBS = JOBS / "youtube"
_yt_procs: dict[str, subprocess.Popen] = {}
_yt_trava = threading.Lock()


def _yt_rodando(vid: str) -> bool:
    proc = _yt_procs.get(vid)
    if proc is not None:
        return proc.poll() is None
    # servidor reiniciado no meio de um download: o job órfão segue atualizando o progresso
    prog = YT_JOBS / vid / "progress.json"
    return (not (YT_JOBS / vid / "result.json").exists() and prog.exists()
            and time.time() - prog.stat().st_mtime < 60)


def _yt_status(vid: str) -> dict:
    job = YT_JOBS / vid
    for arq in ("result.json", "progress.json"):
        try:
            d = json.loads((job / arq).read_text())
            break
        except (OSError, json.JSONDecodeError):
            continue
    else:
        d = {"status": "running", "fase": "preparando", "pct": 0}
    d["id"] = vid
    if d.get("status") == "done":
        nome = Path(d["arquivo"]).relative_to(DATA).as_posix()
        d["video"] = next((v for v in _listar_videos() if v["nome"] == nome), None)
    return d


@app.post("/api/videos/youtube")
def api_youtube():
    """Baixa um vídeo do YouTube para data/lutas/ (H.264 até 720p) em background."""
    link = ((request.get_json(silent=True) or {}).get("url") or "").strip()
    vid = youtube.id_do_video(link)
    if vid is None:
        return jsonify(error="cole o link de um vídeo do YouTube (youtube.com/watch?v=… ou youtu.be/…)"), 400
    pronto = youtube.ja_baixado(vid)
    if pronto is not None:
        nome = pronto.relative_to(DATA).as_posix()
        return jsonify(id=vid, status="done", ja_existia=True,
                       video=next(v for v in _listar_videos() if v["nome"] == nome))
    with _yt_trava:
        if not _yt_rodando(vid):
            job = YT_JOBS / vid
            shutil.rmtree(job, ignore_errors=True)
            job.mkdir(parents=True)
            _yt_procs[vid] = subprocess.Popen(
                [sys.executable, str(REPO / "src" / "youtube.py"), vid, "--job-dir", str(job)],
                cwd=str(REPO / "src"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return jsonify(_yt_status(vid)), 202


@app.get("/api/videos/youtube/<vid>")
def api_youtube_status(vid: str):
    if not youtube.ID_RE.fullmatch(vid):
        return jsonify(error="id inválido"), 400
    if not (YT_JOBS / vid).exists():
        return jsonify(error="nenhum download deste vídeo"), 404
    d = _yt_status(vid)
    if d["status"] == "running" and not _yt_rodando(vid):
        d = {"id": vid, "status": "error", "message": "o download parou sem terminar; tente de novo"}
    return jsonify(d)


@app.get("/media/data/<path:nome>")
def data_video(nome: str):
    if not nome.lower().endswith(VIDEO_EXT):
        abort(404)
    return send_from_directory(DATA, nome)  # bloqueia ../; suporta Range (seek no vídeo)


@app.get("/media/thumb/<path:nome>")
def miniatura(nome: str):
    """Quadro de um vídeo de data/ em JPEG, para os cards (~30% do vídeo, no máx. 20 s).

    Os cards usavam <video>: cada um segue baixando e prende uma das 6 conexões que o navegador
    abre por servidor; com uma dúzia de cards, o player da página ficava na fila para sempre.
    """
    if not nome.lower().endswith(VIDEO_EXT):
        abort(404)
    src = safe_join(str(DATA), nome)
    if src is None or not Path(src).is_file():
        abort(404)
    st = Path(src).stat()
    jpg = THUMBS / (hashlib.sha1(f"{nome}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest() + ".jpg")
    if not jpg.exists():
        cap = cv2.VideoCapture(src)
        fps, n = cap.get(cv2.CAP_PROP_FPS) or 30.0, cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
        cap.set(cv2.CAP_PROP_POS_MSEC, 1000 * min(20.0, 0.3 * n / fps))
        ok, quadro = cap.read()
        cap.release()
        if not ok:
            abort(404)
        h, w = quadro.shape[:2]
        if w > THUMB_LARGURA:
            quadro = cv2.resize(quadro, (THUMB_LARGURA, round(h * THUMB_LARGURA / w)), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", quadro, [cv2.IMWRITE_JPEG_QUALITY, 80])
        THUMBS.mkdir(parents=True, exist_ok=True)
        tmp = jpg.with_suffix(f".{uuid.uuid4().hex}.partial")
        tmp.write_bytes(buf.tobytes())
        os.replace(tmp, jpg)
    return send_file(jpg, mimetype="image/jpeg")


@app.get("/api/base")
def api_base():
    q = sem_acento(request.args.get("q", "").strip())
    if len(q) < 2:
        return jsonify([])
    achados = [r for r in carregar_base()
               if q in sem_acento(r["atleta"]) or q in sem_acento(r["oponente"])
               or q in sem_acento(r["pais"])]
    return jsonify(achados[:60])


@app.get("/api/anotacoes")
def api_anotacoes():
    return jsonify(_listar_anotacoes())


@app.post("/api/anotacoes")
def api_criar_anotacao():
    try:
        doc = anotacao.validar(request.get_json(force=True, silent=True) or {})
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    video = (DATA / doc["video"]).resolve()
    if (DATA.resolve() not in video.parents or video.suffix.lower() not in VIDEO_EXT
            or not video.is_file()):
        return jsonify(error="vídeo não encontrado em data/"), 400
    agora = datetime.now().isoformat(timespec="seconds")
    doc = {"id": uuid.uuid4().hex, "criado_em": agora, "atualizado_em": agora, **doc}
    _gravar_anotacao(doc)
    return jsonify(_com_resumo(doc)), 201


@app.get("/api/anotacoes/<aid>")
def api_anotacao(aid: str):
    return jsonify(_com_resumo(_ler_anotacao(aid)))


def _eh_oponente(meta: dict, outro: dict) -> bool:
    """O outro atleta do mesmo round: canto oposto ou, sem canto, o nome do oponente."""
    if meta.get("cor") and outro.get("cor"):
        return meta["cor"] != outro["cor"]
    nome = sem_acento(meta.get("oponente", "").strip())
    return bool(nome) and sem_acento(outro.get("atleta", "").strip()) == nome


@app.get("/api/anotacoes/<aid>/oponente")
def api_anotacao_oponente(aid: str):
    """Anotação do oponente no mesmo vídeo e round (a mais recente), ou null."""
    doc = _ler_anotacao(aid)
    meta = doc["meta"]
    if not meta.get("round"):
        return jsonify(None)
    achado = next((a for a in _listar_anotacoes()
                   if a["id"] != aid and a["video"] == doc["video"]
                   and str(a["meta"].get("round", "")) == str(meta["round"])
                   and _eh_oponente(meta, a["meta"])), None)
    if achado is None:
        return jsonify(None)
    outro = _ler_anotacao(achado["id"])
    return jsonify({"id": outro["id"], "meta": outro["meta"], "resumo": anotacao.resumir(outro)})


@app.put("/api/anotacoes/<aid>")
def api_salvar_anotacao(aid: str):
    antigo = _ler_anotacao(aid)
    try:
        novo = anotacao.validar(request.get_json(force=True, silent=True) or {})
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    doc = {**antigo, **novo, "video": antigo["video"],
           "atualizado_em": datetime.now().isoformat(timespec="seconds")}
    _gravar_anotacao(doc)
    return jsonify(_com_resumo(doc))


@app.delete("/api/anotacoes/<aid>")
def api_apagar_anotacao(aid: str):
    p = _caminho_anotacao(aid)
    if not p.exists():
        abort(404, "anotação não encontrada")
    p.unlink()
    return "", 204


@app.get("/api/anotacoes/<aid>/<tipo>.csv")
def api_anotacao_csv(aid: str, tipo: str):
    doc = _ler_anotacao(aid)
    base = f"{secure_filename(doc['meta'].get('atleta') or 'atleta')}_R{doc['meta'].get('round') or '?'}"
    if tipo == "linha":
        return _csv(anotacao.csv_linhas([doc]), f"{base}_linha.csv")
    if tipo == "intervalos":
        return _csv(anotacao.csv_intervalos(doc), f"{base}_intervalos.csv")
    if tipo == "acoes":
        return _csv(anotacao.csv_acoes(doc), f"{base}_acoes.csv")
    abort(404)


@app.get("/api/planilha.csv")
def api_planilha():
    """Planilha v2.0 completa: 1 linha por anotação (atleta × round)."""
    docs = [_ler_anotacao(a["id"]) for a in _listar_anotacoes()]
    return _csv(anotacao.csv_linhas(docs), "planilha_v2.csv")


@app.post("/api/analyze")
def analyze():
    demo = request.form.get("demo")
    if demo:
        src = REPO / "data" / secure_filename(demo)
        if not src.exists():
            return jsonify(error="clipe de exemplo não encontrado"), 404
    else:
        file = request.files.get("video")
        if file is None or file.filename == "":
            return jsonify(error="envie um arquivo de vídeo (campo 'video')"), 400
        if not file.filename.lower().endswith((".mp4", ".mov", ".avi", ".mkv", ".webm")):
            return jsonify(error="formato não suportado — use mp4/mov/avi/mkv/webm"), 400
        UPLOADS.mkdir(parents=True, exist_ok=True)
        job_id = uuid.uuid4().hex
        src = UPLOADS / f"{job_id}_{secure_filename(file.filename)}"
        file.save(src)

    job_id = uuid.uuid4().hex
    job_dir = JOBS / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    (job_dir / "source.txt").write_text(str(src))

    subprocess.Popen(
        [sys.executable, str(REPO / "src" / "analyze.py"),
         "--source", str(src), "--job-dir", str(job_dir)],
        cwd=str(REPO / "src"),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return jsonify(job_id=job_id), 202


@app.get("/api/job/<job_id>")
def job_status(job_id: str):
    if not re.fullmatch(r"[0-9a-f]{32}", job_id):
        return jsonify(error="id inválido"), 400
    job_dir = JOBS / job_id
    progress = job_dir / "progress.json"
    result = job_dir / "result.json"

    if result.exists():
        try:
            payload = json.loads(result.read_text())
        except json.JSONDecodeError:
            payload = {"status": "error", "message": "resultado corrompido"}
        if payload.get("status") == "done":
            payload["video_url"] = f"/media/jobs/{job_id}/annotated.mp4"
        return jsonify(payload)

    if progress.exists():
        try:
            return jsonify(json.loads(progress.read_text()))
        except json.JSONDecodeError:
            pass
    return jsonify(status="queued", pct=0, punches=0)


@app.get("/media/annotated.mp4")
def preset_video():
    return send_from_directory(OUT, "annotated.mp4")


@app.get("/media/jobs/<job_id>/<path:filename>")
def job_video(job_id: str, filename: str):
    if not re.fullmatch(r"[0-9a-f]{32}", job_id):
        return jsonify(error="id inválido"), 400
    return send_from_directory(JOBS / job_id, filename)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 para acessar de outro aparelho na rede")
    ap.add_argument("--port", type=int, default=5000)
    args = ap.parse_args()
    print(f"Frami 2.0 web — http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=False, threaded=True)
