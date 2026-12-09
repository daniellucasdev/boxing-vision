# Frami 2.0 — demonstração (front estático)

Esta branch (`demo`) é um **front-end demonstrativo** do projeto Frami 2.0: análise automática de boxe
olímpico por visão computacional. Não tem backend — só os dados que o pipeline local gerou e os
vídeos dos rounds (transmissão original, sem áudio), servidos como arquivos estáticos.

> Os `.mp4` dos rounds **não entram no git** (`.gitignore`): são copyright de transmissão e vão só no
> deploy (a CLI da Vercel envia o que está no disco).

## Páginas

| Rota | O que mostra |
|---|---|
| `/` | O que o projeto mede (4 estados), o pipeline em 6 etapas, números verificados × preliminares |
| `/replay` | Esqueleto dos dois atletas por round desenhado sobre a transmissão original (keypoints do YOLO-pose, 12 quadros/s), estados por canto e golpes na timeline, cronológico; clique num golpe pula até ele |
| `/perfis` | Os 4 atletas lado a lado: métricas por round, percentil contra a base MHdS, rótulo com evidência, relatório em texto |
| `/dados` | Base MHdS, auditoria, o que a base responde sobre D1–D4, validações (P12, A1) e limitações |

## Como os dados são gerados

Tudo vem de `outputs/` do repositório principal (`main`): `serie.npz` (keypoints), `eventos.json`
(golpes), `data/anotacoes/` (pré-anotação E5), `outputs/perfis/` e `docs/perfis/` (perfil e relatório).
Um script de build converte para:

- `data/lutas.json` — lutas, cantos, inícios dos rounds, eventos, estados, resumo
- `data/<luta>/r<i>.bin` — keypoints `Int16` (amostras, 2 atletas, 17, 2), normalizados 0–1000, −1 sem pose
- `data/perfis.json` — perfis + relatório em HTML
- `data/<luta>/r<i>.mp4` — o round cortado da transmissão (640×360, H.264 CRF 28, sem áudio, `+faststart`); só com `--video`

Os números são da **pré-anotação automática sem revisão humana** — as páginas dizem isso onde importa.

## Regenerar e publicar

No repo principal: `.venv/bin/python scripts/build_demo_data.py /Users/dan/Desktop/boxing-vision-demo --video`
→ no worktree: `git add` (código) → `git push` → `vercel deploy --prod --yes`.

## Rodar local

Qualquer servidor estático na raiz desta branch: `python3 -m http.server 8080`.

## Deploy

Vercel (projeto `frami-demo`, estático, `cleanUrls`). Atualizar = regenerar os dados, commitar e
`vercel deploy --prod`.
