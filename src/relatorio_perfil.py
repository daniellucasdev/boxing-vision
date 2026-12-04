"""E7 — relatório de perfil em PT-BR escrito pelo Claude a partir do JSON do src/perfil.py.

O modelo SÓ interpreta números já calculados (médias por atleta, percentis contra a base,
rótulos com evidência). Ele não cria métricas nem participou da medição (docs/plano_v2.md §6).
O texto sai com um cabeçalho que diz o transporte e a data, para o leitor saber o que é gerado.

Transporte, nesta ordem:
  1. CLI do Claude Code (`claude -p`) — roda na assinatura, sem chave de API nem crédito à parte.
     É o padrão quando o comando `claude` existe. O prompt vai como pergunta única (1 turno,
     sem ferramentas), então o modelo só escreve.
  2. SDK da Anthropic — só com --sdk (ou sem o CLI): precisa de ANTHROPIC_API_KEY válida no .env.

CLI:
  python src/relatorio_perfil.py                 # todos os perfis em outputs/perfis/
  python src/relatorio_perfil.py keno_marley     # um atleta
  python src/relatorio_perfil.py --sdk           # forçar a API (precisa de chave)
  → docs/perfis/<slug>.md
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PERFIS = REPO / "outputs" / "perfis"
SAIDA = REPO / "docs" / "perfis"
MODELO_PADRAO_SDK = "claude-opus-5-5"
CLI_TIMEOUT_S = 240

SYSTEM = """Você é analista de boxe olímpico escrevendo para a comissão técnica de um atleta.
Você recebe um JSON com métricas JÁ CALCULADAS de um atleta: médias por round (medias), a posição
de cada métrica na base de referência (percentis, 0 = menor, 100 = maior, dentro de sexo + categoria),
os rounds individualmente (rounds), rótulos de estilo automáticos com a evidência que os acionou
(rotulos) e a variação do R1 ao R3 (fadiga_r1_r3_pct).

Escreva em português do Brasil, para um técnico ler em 2 minutos, em Markdown:

### Resumo do estilo
3 a 4 frases: como o atleta luta, com os números que sustentam cada frase.

### Pontos fortes
2 a 4 bullets. Um ponto só é "forte" se o percentil for >= 70 ou se a métrica sem percentil for
claramente favorável; cite o número e o percentil (ex.: "2,5 golpes/s em ataque — percentil 77").

### Padrões e atenção
2 a 4 bullets: o que fica abaixo da categoria (percentil <= 30), o que chama atenção nos rounds
(queda ou crescimento do R1 ao R3) e o que os rótulos não pegaram.

### Sugestões de treinho
2 a 3 bullets, cada uma amarrada a uma métrica do JSON. Não invente exercícios sem número que os justifique.

Regras:
- Use SOMENTE números do JSON. Não calcule nada novo, não compare com atletas que não estão no JSON.
- Quando o percentil for null, escreva "sem referência na base" — não estime nem infira valor algum.
- "pct_desl_com_direcao" baixo significa que a direção do deslocamento não foi medida; diga isso
  em vez de interpretar mobilidade a partir de um dado que quase não existe.
- fonte = "pré-anotação E5" significa que os números vêm das regras automáticas, não de um juiz
  humano: alerte que o retrato é preliminar.
- Sem adjetivos vazios ("incrível", "excelente"); tom direto, frases curtas. Máximo ~350 palavras.
"""


def _env() -> dict[str, str]:
    """Lê o .env do repositório (chave=valor, # comenta) sem depender de python-dotenv."""
    env = {}
    p = REPO / ".env"
    if p.exists():
        for linha in p.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            k, v = linha.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def _claude_cli(perfil: dict, modelo: str | None = None) -> str:
    """Uma pergunta só ao Claude Code (1 turno, sem ferramentas): o modelo só escreve.

    Autentica pelo login do usuário ou por CLAUDE_CODE_OAUTH_TOKEN (de `claude setup-token`),
    inclusive o que estiver no .env — assim quem recebe o .env do projeto roda sem configurar nada.
    """
    cmd = [shutil.which("claude") or "claude", "-p", json.dumps(perfil, ensure_ascii=False),
           "--system-prompt", SYSTEM, "--output-format", "text", "--max-turns", "1"]
    if modelo:
        cmd += ["--model", modelo]
    env = dict(os.environ)
    token = _env().get("CLAUDE_CODE_OAUTH_TOKEN")
    if token:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=CLI_TIMEOUT_S, cwd=str(REPO), env=env)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300] or "claude -p falhou")
    return r.stdout.strip()


def escrever(perfil: dict, modelo: str | None = None, sdk: bool = False) -> tuple[str, str]:
    """Devolve (texto do relatório com cabeçalho, transporte usado)."""
    if not sdk and shutil.which("claude"):
        texto = _claude_cli(perfil, modelo)
        transporte = f"Claude Code CLI (`claude -p`, assinatura){' — modelo ' + modelo if modelo else ''}"
    else:
        texto = _sdk(perfil, modelo)
        transporte = f"API da Anthropic — modelo {modelo or MODELO_PADRAO_SDK}"
    cab = (f"# Relatório de perfil — {perfil['atleta']} ({perfil['pais']})\n\n"
           f"> Gerado em {date.today().isoformat()} por {transporte}, a partir de "
           f"`outputs/perfis/{slug_de(perfil['atleta'])}.json` (`src/perfil.py`). "
           f"Os números são do perfil; o modelo só escreveu a leitura. Fonte das anotações: "
           f"{perfil['fonte']}.\n\n")
    return cab + texto + "\n", transporte


def _sdk(perfil: dict, modelo: str | None) -> str:
    from anthropic import Anthropic

    env = _env()
    chave = os.environ.get("ANTHROPIC_API_KEY") or env.get("ANTHROPIC_API_KEY")
    if not chave:
        raise SystemExit("ANTHROPIC_API_KEY ausente: copie .env.example para .env e preencha")
    modelo = modelo or os.environ.get("CLAUDE_MODEL") or env.get("CLAUDE_MODEL") or MODELO_PADRAO_SDK
    cliente = Anthropic(api_key=chave)
    try:
        msg = cliente.messages.create(
            model=modelo, max_tokens=1400, system=SYSTEM,
            messages=[{"role": "user", "content": json.dumps(perfil, ensure_ascii=False)}],
        )
    except Exception as exc:  # noqa: BLE001 — erro da API vira instrução, não traceback
        nome = type(exc).__name__
        if "authentication" in str(exc).lower() or "401" in str(exc):
            raise SystemExit("chave recusada pela Anthropic (401): gere outra em "
                             "console.anthropic.com → API Keys e atualize ANTHROPIC_API_KEY no .env "
                             "(ou use o CLI do Claude Code: rode sem --sdk)") from exc
        if "404" in str(exc) or "not_found" in str(exc).lower():
            raise SystemExit(f"modelo '{modelo}' não encontrado: ajuste CLAUDE_MODEL no .env") from exc
        raise SystemExit(f"{nome}: {str(exc)[:200]}") from exc
    return "".join(getattr(b, "text", "") for b in msg.content).strip()


def slug_de(nome: str) -> str:
    import re

    import unicodedata
    s = "".join(c for c in unicodedata.normalize("NFD", nome.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_") or "atleta"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("slugs", nargs="*", help="slugs em outputs/perfis/ (padrão: todos)")
    ap.add_argument("--modelo", help="modelo (no CLI: alias como opus/sonnet; no SDK: id completo)")
    ap.add_argument("--sdk", action="store_true", help="usar a API da Anthropic em vez do CLI do Claude Code")
    args = ap.parse_args()

    arquivos = [PERFIS / f"{s}.json" for s in args.slugs] or sorted(PERFIS.glob("*.json"))
    if not arquivos:
        sys.exit(f"nenhum perfil em {PERFIS.relative_to(REPO)}/ — rode python src/perfil.py antes")
    SAIDA.mkdir(parents=True, exist_ok=True)
    for arq in arquivos:
        if not arq.exists():
            print(f"sem perfil: {arq.name}")
            continue
        perfil = json.loads(arq.read_text(encoding="utf-8"))
        rel, transporte = escrever(perfil, args.modelo, sdk=args.sdk)
        destino = SAIDA / f"{arq.stem}.md"
        destino.write_text(rel, encoding="utf-8")
        print(f"{perfil['atleta']:<16} → {destino.relative_to(REPO)} ({len(rel.split())} palavras, {transporte})")


if __name__ == "__main__":
    main()
