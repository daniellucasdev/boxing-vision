"""Baixar lutas do YouTube para data/lutas/ (yt-dlp + ffmpeg do Homebrew).

Terminal:
  python src/youtube.py "<link>"                          # → data/lutas/<titulo>.mp4
  python src/youtube.py "<link>" --nome pan2023_final_x   # nome escolhido

A web chama este script em subprocesso com --job-dir e acompanha progress.json/result.json.

O yt-dlp usado é o do Homebrew, não o do .venv: ele precisa acompanhar as mudanças do YouTube,
e as versões novas não rodam no Python 3.9 do .venv. O do Homebrew traz o próprio Python e o
deno (JavaScript que o YouTube passou a exigir). Instalar: brew install yt-dlp ffmpeg;
quando o YouTube mudar de novo: brew upgrade yt-dlp.

Formato: H.264 + AAC em mp4, até 720p. Toca no navegador e abre no OpenCV; acima de 720p o
YOLO-pose não ganha nada (ele redimensiona para 640) e uma luta inteira passa de 1 GB.
Ao lado do vídeo fica <nome>.fonte.json (link, título, canal, data): a origem para
docs/fontes_videos.md, e o que evita baixar o mesmo vídeo duas vezes.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, urlparse

import cv2

from base_mhds import sem_acento

REPO = Path(__file__).resolve().parent.parent
LUTAS = REPO / "data" / "lutas"
ALTURA_MAX = 720
FORMATO = (f"bv*[vcodec^=avc1][height<={ALTURA_MAX}]+ba[ext=m4a]"
           f"/b[vcodec^=avc1][height<={ALTURA_MAX}]")
ID_RE = re.compile(r"[A-Za-z0-9_-]{11}")
HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com",
         "youtube-nocookie.com", "www.youtube-nocookie.com"}
# pastas do Homebrew primeiro: o yt-dlp do .venv (se houver) é antigo e o YouTube o recusa
PASTAS_BREW = ("/opt/homebrew/bin", "/usr/local/bin")
FONTE = ".fonte.json"  # origem do vídeo, ao lado do mp4

Progresso = Callable[[dict], None]


class ErroYoutube(RuntimeError):
    pass


def id_do_video(link: str) -> str | None:
    """ID de 11 caracteres de um link do YouTube (watch, youtu.be, shorts, live, embed)."""
    link = link.strip()
    if ID_RE.fullmatch(link):
        return link
    if "://" not in link:
        link = "https://" + link
    try:
        u = urlparse(link)
    except ValueError:
        return None
    host = (u.hostname or "").lower()
    partes = [p for p in u.path.split("/") if p]
    vid = None
    if host == "youtu.be" and partes:
        vid = partes[0]
    elif host in HOSTS:
        if u.path == "/watch":
            vid = (parse_qs(u.query).get("v") or [None])[0]
        elif len(partes) >= 2 and partes[0] in ("shorts", "live", "embed", "v"):
            vid = partes[1]
    return vid if vid and ID_RE.fullmatch(vid) else None


def programa(nome: str) -> str:
    """Caminho do yt-dlp/ffmpeg: FRAMI_YTDLP/FRAMI_FFMPEG, Homebrew ou PATH (fora do .venv)."""
    env = os.environ.get(f"FRAMI_{nome.upper().replace('-', '')}")
    if env:
        return env
    for pasta in PASTAS_BREW:
        p = Path(pasta) / nome
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    achado = shutil.which(nome)
    if achado and not Path(achado).resolve().is_relative_to(Path(sys.prefix).resolve()):
        return achado
    raise ErroYoutube(f"{nome} não encontrado. Instale com: brew install yt-dlp ffmpeg")


def _ambiente() -> dict:
    # o yt-dlp procura o deno (JavaScript do YouTube) no PATH; o Finder abre o Terminal sem o brew
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([*PASTAS_BREW, env.get("PATH", "")])
    return env


def ja_baixado(vid: str, pasta: Path = LUTAS) -> Path | None:
    """Vídeo deste ID já em data/lutas/ (pelo .fonte.json gravado no download)."""
    if not pasta.exists():
        return None
    for fonte in pasta.glob("*" + FONTE):
        try:
            if json.loads(fonte.read_text()).get("id") != vid:
                continue
        except (OSError, json.JSONDecodeError):
            continue
        video = fonte.with_name(fonte.name.removesuffix(FONTE) + ".mp4")
        if video.is_file():
            return video
    return None


def nome_de_arquivo(titulo: str, vid: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", sem_acento(titulo)).strip("_")
    if len(slug) > 60:  # corta numa palavra inteira
        corte = slug[:61].rfind("_")
        slug = slug[:corte] if corte > 0 else slug[:60]
    return slug or vid


def _destino_livre(pasta: Path, nome: str) -> Path:
    destino = pasta / f"{nome}.mp4"
    n = 2
    while destino.exists() or destino.with_suffix(FONTE).exists():
        destino = pasta / f"{nome}_{n}.mp4"
        n += 1
    return destino


def _ultimos_erros(linhas: list[str]) -> str:
    erros = [l.removeprefix("ERROR: ").strip() for l in linhas if l.startswith("ERROR:")]
    return erros[-1] if erros else (linhas[-1].strip() if linhas else "yt-dlp falhou")


def _info(link: str, ytdlp: str) -> dict:
    r = subprocess.run([ytdlp, "-J", "--no-playlist", "-f", FORMATO, "--", link],
                       capture_output=True, text=True, env=_ambiente())
    if r.returncode != 0:
        msg = _ultimos_erros(r.stderr.splitlines())
        if "Requested format is not available" in msg:
            msg = f"o YouTube não oferece este vídeo em H.264 até {ALTURA_MAX}p"
        raise ErroYoutube(msg)
    return json.loads(r.stdout)


def _acompanhar(proc: subprocess.Popen, tamanhos: dict, base: dict, progresso: Progresso) -> list[str]:
    """Lê a saída do yt-dlp e soma o progresso de vídeo + áudio (baixados um depois do outro).

    Devolve as últimas linhas que não são de progresso, para a mensagem de erro.
    """
    baixados: dict[str, int] = {}
    outras: list[str] = []
    for linha in proc.stdout:  # type: ignore[union-attr]
        if not linha.startswith("FRAMI|"):
            if linha.startswith("[Merger]"):
                progresso({**base, "fase": "juntando", "pct": 99,
                           "mb": round(sum(baixados.values()) / 1e6, 1)})
            outras = (outras + [linha])[-40:]
            continue
        fid, feito, total, estimado = linha.strip().split("|")[1:5]
        baixados[fid] = int(float(feito)) if feito != "NA" else 0
        conhecido = next((int(float(t)) for t in (total, estimado) if t != "NA" and float(t) > 0), 0)
        if conhecido:
            tamanhos[fid] = conhecido
        soma = sum(tamanhos.values())
        pct = min(99.0, 100 * sum(baixados.values()) / soma) if soma else 0.0
        progresso({**base, "fase": "baixando", "pct": round(pct, 1),
                   "mb": round(sum(baixados.values()) / 1e6, 1)})
    return outras


def baixar(link: str, trabalho: Path, pasta: Path = LUTAS, nome: str | None = None,
           progresso: Progresso = lambda p: None) -> dict:
    """Baixa o vídeo do link para `pasta`. `trabalho` guarda os arquivos parciais.

    Devolve {"arquivo", "id", "titulo", "canal", ...}; o mp4 só aparece em `pasta` pronto e
    conferido, para a lista de vídeos da web nunca mostrar um arquivo pela metade.
    """
    vid = id_do_video(link)
    if vid is None:
        raise ErroYoutube("não parece um link de vídeo do YouTube")
    pronto = ja_baixado(vid, pasta)
    if pronto is not None:
        return {**json.loads(pronto.with_suffix(FONTE).read_text()),
                "arquivo": str(pronto), "ja_existia": True}

    ytdlp, ffmpeg = programa("yt-dlp"), programa("ffmpeg")
    url = f"https://www.youtube.com/watch?v={vid}"
    progresso({"status": "running", "fase": "preparando", "pct": 0})
    info = _info(url, ytdlp)
    titulo = info.get("title") or vid
    formatos = info.get("requested_formats") or [info]
    tamanhos = {f["format_id"]: f.get("filesize") or f.get("filesize_approx") or 0 for f in formatos}
    base = {"status": "running", "titulo": titulo, "duracao_s": info.get("duration"),
            "altura": info.get("height")}
    progresso({**base, "fase": "baixando", "pct": 0, "mb": 0})

    trabalho.mkdir(parents=True, exist_ok=True)
    info_json = trabalho / "info.json"
    info_json.write_text(json.dumps(info))
    cmd = [ytdlp, "--load-info-json", str(info_json), "-f", FORMATO,
           "--merge-output-format", "mp4", "--ffmpeg-location", ffmpeg,
           "-o", str(trabalho / "video.%(ext)s"), "--no-mtime", "--newline", "--progress",
           "--progress-template",
           "download:FRAMI|%(info.format_id)s|%(progress.downloaded_bytes)s"
           "|%(progress.total_bytes)s|%(progress.total_bytes_estimate)s"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            env=_ambiente(), bufsize=1)
    outras = _acompanhar(proc, tamanhos, base, progresso)
    if proc.wait() != 0:
        raise ErroYoutube(_ultimos_erros(outras))

    baixado = trabalho / "video.mp4"
    if not baixado.is_file():
        raise ErroYoutube("o yt-dlp terminou sem gerar o mp4")
    cap = cv2.VideoCapture(str(baixado))
    quadros = cap.get(cv2.CAP_PROP_FRAME_COUNT) if cap.isOpened() else 0
    cap.release()
    if quadros <= 0:
        raise ErroYoutube("o vídeo baixado não abre no OpenCV")

    pasta.mkdir(parents=True, exist_ok=True)
    destino = _destino_livre(pasta, nome or nome_de_arquivo(titulo, vid))
    fonte = {"id": vid, "url": url, "titulo": titulo,
             "canal": info.get("channel") or info.get("uploader"),
             "duracao_s": info.get("duration"), "altura": info.get("height"),
             "formato": info.get("format_id"), "baixado_em": date.today().isoformat()}
    destino.with_suffix(FONTE).write_text(json.dumps(fonte, ensure_ascii=False, indent=2))
    os.replace(baixado, destino)
    info_json.unlink(missing_ok=True)
    return {**fonte, "arquivo": str(destino), "ja_existia": False}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("link")
    ap.add_argument("--nome", help="nome do arquivo sem .mp4 (padrão: título do vídeo)")
    ap.add_argument("--job-dir", help="usado pela web: grava progress.json e result.json")
    args = ap.parse_args()

    if args.job_dir:
        trabalho = Path(args.job_dir)
        trabalho.mkdir(parents=True, exist_ok=True)

        def progresso(p: dict) -> None:
            tmp = trabalho / "progress.json.tmp"
            tmp.write_text(json.dumps(p, ensure_ascii=False))
            os.replace(tmp, trabalho / "progress.json")

        try:
            res = {"status": "done", **baixar(args.link, trabalho, nome=args.nome, progresso=progresso)}
        except Exception as exc:  # noqa: BLE001 — job isolado: erro vira resultado consultável
            msg = str(exc) if isinstance(exc, ErroYoutube) else f"{type(exc).__name__}: {exc}"
            res = {"status": "error", "message": msg}
        (trabalho / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2))
        return

    def no_terminal(p: dict) -> None:
        print(f"\r{p.get('fase', '')}: {p.get('pct', 0):5.1f}%  {p.get('mb', 0):7.1f} MB",
              end="", flush=True)

    trabalho = REPO / "outputs" / "jobs" / "youtube" / f"cli_{os.getpid()}"
    try:
        res = baixar(args.link, trabalho, nome=args.nome, progresso=no_terminal)
    except ErroYoutube as exc:
        sys.exit(f"\nErro: {exc}")
    finally:
        shutil.rmtree(trabalho, ignore_errors=True)
    print(f"\n{'Já estava em' if res['ja_existia'] else 'Salvo em'} {res['arquivo']}")
    print(f"{res['titulo']} — {res['canal']} ({res['url']})")


if __name__ == "__main__":
    main()
