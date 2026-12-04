"""Roadmap do Frami 2.0 como árvore de skills (fonte da página /roadmap).

Cada nó: id, titulo, tag (etapa/validação), status (done | parcial | andamento | pendente),
lane (coluna da árvore), ord (linha dentro da coluna), deps (nó de que depende — a bolinha
puxa a linha daí) e desc (texto do painel ao clicar).
"""

from __future__ import annotations

LANES = [
    "Fundação",
    "Base & juiz",
    "Pipeline automático",
    "Validação do automático",
    "Golpes & desfecho",
    "Infra & definições",
    "Fronteira",
]

NOS: list[dict] = [
    # ---- lane 0: Fundação ----
    {"id": "f0", "titulo": "Fase 0 — pose + tracking", "tag": "F0", "status": "done",
     "lane": 0, "ord": 0, "deps": [],
     "desc": "YOLO11-pose + ByteTrack rodando em vídeo de luta no MPS do Mac. Base de tudo."},
    {"id": "f1", "titulo": "Fase 1 — features + contador", "tag": "F1", "status": "done",
     "lane": 0, "ord": 1, "deps": ["f0"],
     "desc": "Velocidade e extensão do punho, distância à cabeça do oponente, contador por regras "
             "com pico local e refratário. Hoje é a base de n_ataque."},
    {"id": "gating", "titulo": "Slots A/B + gating", "tag": "F1", "status": "done",
     "lane": 0, "ord": 2, "deps": ["f1"],
     "desc": "2 slots espaciais com gating de distância/escala contra juiz e plateia. "
             "Evoluído para a identidade por cor da E3, que é mais robusta."},
    {"id": "web", "titulo": "Interface web", "tag": "Web", "status": "done",
     "lane": 0, "ord": 3, "deps": ["f0"],
     "desc": "Flask na :5000: início com luta pré-analisada, análise de clipes com progresso ao "
             "vivo. Depois ganhou modo juiz, golpes e planilha v2.0."},
    {"id": "r5", "titulo": "R5 — retestar análise pela home", "tag": "R5", "status": "done",
     "lane": 0, "ord": 4, "deps": ["web"],
     "desc": "Fluxo completo pela home nova: progresso ao vivo, resultado com cards por canto, vídeo "
             "H.264 servido com Range. Rede de segurança garantir_h264() transcodifica se o OpenCV "
             "cair em FMP4. Falta só um clique num Chrome real (headless não decodifica vídeo)."},

    # ---- lane 1: Base & juiz ----
    {"id": "e0", "titulo": "E0 — base MHdS em CSV", "tag": "E0", "status": "done",
     "lane": 1, "ord": 0, "deps": [],
     "desc": "786 rounds 2023–24 (Olímpiadas + Pan) + 248 de 2020, com pausa v2.0 (clinch "
             "absorvido) e luta_id. Ground truth e referência de pace."},
    {"id": "e1", "titulo": "E1 — modo juiz", "tag": "E1", "status": "done",
     "lane": 1, "ord": 1, "deps": ["e0"],
     "desc": "Anotação a 0,125× com teclado, salvamento automático, comparação com a base. "
             "Critério de pronto: V1."},
    {"id": "e2", "titulo": "E2 — estudo da base", "tag": "E2", "status": "done",
     "lane": 1, "ord": 2, "deps": ["e0"],
     "desc": "Pace por sexo/categoria/round, ciclos 2020 × 2023–24, vencedor × perdedor, "
             "estilos. docs/estudo_base.md + figuras."},
    {"id": "juizyt", "titulo": "Lutas do YouTube pela interface", "tag": "Web", "status": "andamento",
     "lane": 1, "ord": 3, "deps": ["e1", "web"],
     "desc": "Link colado no modo juiz vira download em data/lutas/ (yt-dlp do Homebrew, H.264 "
             "720p, origem em <nome>.fonte.json). Funcional e documentado; falta o commit."},
    {"id": "datasetb", "titulo": "Dataset B — vídeos completos", "tag": "Dados", "status": "parcial",
     "lane": 1, "ord": 4, "deps": ["juizyt"],
     "desc": "4 lutas na base já em data/lutas (2 do Pan 2023 em lutas.py; 2 finais de Paris 2024 baixadas "
             "em 03/12 — Khelif × Yang 720p, Muydinkhujaev × Verde 480p — falta marcar os rounds). Paris "
             "não está no YouTube oficial (só VOD em olympics.com); resto vem de uploads de imprensa."},
    {"id": "datasetc", "titulo": "Dataset C — anotação temporal", "tag": "Dados", "status": "pendente",
     "lane": 1, "ord": 5, "deps": ["e1"],
     "desc": "Ground truth por frame: 4 estados, direção, golpe × finta, bloqueio × esquiva × "
             "guarda. ~36 h de anotação. É a contribuição da dissertação e o treino do E6."},

    # ---- lane 2: Pipeline automático ----
    {"id": "e3", "titulo": "E3 — identidade por cor", "tag": "E3", "status": "done",
     "lane": 2, "ord": 1, "deps": ["f0"],
     "desc": "Vermelho/Azul medidos no colete, calção e luvas + detector de cortes de câmera. "
             "Liga direto na coluna cor da base; juiz/plateia descartados."},
    {"id": "e4", "titulo": "E4 — deslocamento + câmera", "tag": "E4", "status": "done",
     "lane": 2, "ord": 2, "deps": ["e3"],
     "desc": "Compensação do movimento da câmera + decomposição frente/trás/lateral do ponto de "
             "vista do atleta. Mede só com os pés no quadro (19–28% do round) → proporções."},
    {"id": "e5", "titulo": "E5 — 4 estados por regras", "tag": "E5", "status": "done",
     "lane": 2, "ord": 3, "deps": ["e4", "e0"],
     "desc": "Estados automáticos calibrados na base → pré-anotação no modo juiz. Médias batem "
             "nas 2 lutas do Pan; erro por linha ~6 s (ataque/defesa) e ~15 s (pausa/deslocamento)."},
    {"id": "p2", "titulo": "P2 — identidade numa luta inteira", "tag": "P2", "status": "pendente",
     "lane": 2, "ord": 4, "deps": ["e3", "datasetb"],
     "desc": "Assistir o annotated.mp4 de uma luta completa contando erros de rótulo a cada 10 s. "
             "Aceite: ≥ 95% dos rótulos certos."},
    {"id": "p345", "titulo": "P3–P5 — outras transmissões", "tag": "P3", "status": "pendente",
     "lane": 2, "ord": 5, "deps": ["e3", "datasetb"],
     "desc": "Identidade, cortes e repetições dentro do round em Paris 2024, mundiais e "
             "qualificatórios (uniformes atípicos, iluminação diferente)."},
    {"id": "p12", "titulo": "P12 — início dos rounds automático", "tag": "P12", "status": "pendente",
     "lane": 2, "ord": 6, "deps": ["datasetb"],
     "desc": "Hoje --rounds é manual. Testar OCR do relógio do placar (o achado sem OCR não "
             "generalizou: dígitos de 4–6 px em 360p). Precisa dos vídeos da base em resolução maior."},

    # ---- lane 3: Validação do automático ----
    {"id": "p1", "titulo": "P1 — contador × humano", "tag": "P1", "status": "pendente",
     "lane": 3, "ord": 1, "deps": ["f1", "e1"],
     "desc": "Anotar o olympic.mp4 só com G/F e comparar com o contador por atleta. A revisão do "
             "P13 resolve a parte \"não era golpe / era finta\"."},
    {"id": "p6p7", "titulo": "P6/P7 — deslocamento × juiz", "tag": "P6", "status": "pendente",
     "lane": 3, "ord": 2, "deps": ["e4", "datasetb"],
     "desc": "Concordância da direção com anotação humana e calibração dos limiares (parado "
             "0,25 corpo/s, trecho 0,2 s, janela 0,5 s — escolhidos por bom senso)."},
    {"id": "p9", "titulo": "P9 — pré-anotação × corrigida", "tag": "P9", "status": "pendente",
     "lane": 3, "ord": 3, "deps": ["e5", "e1"],
     "desc": "Corrigir 1 round pré-anotado no modo juiz: % do tempo no mesmo estado, matriz de "
             "confusão e quanto tempo a pré-anotação economiza."},
    {"id": "p10", "titulo": "P10 — pausa em close e advertências", "tag": "P10", "status": "pendente",
     "lane": 3, "ord": 4, "deps": ["p9"],
     "desc": "R3 de La Cruz × Keno: base marca 65–73 s de pausa, regras acham 31 s. Classificar o "
             "que falta: advertência, clinch em close (YOLO junta os atletas), contagem."},
    {"id": "p11", "titulo": "P11 — limiares da E5 em outras lutas", "tag": "P11", "status": "pendente",
     "lane": 3, "ord": 5, "deps": ["e5", "datasetb"],
     "desc": "Clinch, janela do ataque e alcance da defesa calibrados em 2 lutas da mesma "
             "transmissão. Repetir em ≥ 2 lutas de outra competição."},

    # ---- lane 4: Golpes & desfecho ----
    {"id": "golpes", "titulo": "Tipo de golpe por regras", "tag": "E6", "status": "parcial",
     "lane": 4, "ord": 1, "deps": ["f1", "e3"],
     "desc": "Jab/direto/cruzado/gancho × mão da frente/de trás. ~22% dos golpes com tipo; jab e "
             "direto bons a olho, gancho fraco. Sem gabarito ainda (a base não tem tipo)."},
    {"id": "p13", "titulo": "P13 — revisão /golpes (gabarito)", "tag": "P13", "status": "pendente",
     "lane": 4, "ord": 2, "deps": ["golpes", "datasetb"],
     "desc": "~7 min por round revisando tipo e mão. Gera o gabarito do E6, a precisão do "
             "contador e a calibração dos limiares."},
    {"id": "p14", "titulo": "P14 — mão e guarda", "tag": "P14", "status": "pendente",
     "lane": 4, "ord": 3, "deps": ["p13"],
     "desc": "Troca esquerda/direita do YOLO em atleta de costas; canhotos e troca de guarda no "
             "round dependem da guarda estar certa."},
    {"id": "acertos", "titulo": "Golpe que acertou por regras", "tag": "E8", "status": "parcial",
     "lane": 4, "ord": 4, "deps": ["golpes", "e3"],
     "desc": "Cabeça × tórax × bloqueado × errou (n_acertos_cabeca/torax, pct_acerto). Só ~1/4 "
             "dos golpes recebe desfecho (longe, de costas, colados, corte)."},
    {"id": "p15", "titulo": "P15 — conferência do desfecho", "tag": "P15", "status": "pendente",
     "lane": 4, "ord": 5, "deps": ["acertos"],
     "desc": "Sortear ~30 golpes com desfecho por luta e conferir quadro a quadro. Decide se "
             "pct_acerto serve para o perfil (E7) e calibra os limiares."},

    # ---- lane 5: Infra & definições ----
    {"id": "a1", "titulo": "A1 — Python ≥ 3.10", "tag": "A1", "status": "done",
     "lane": 5, "ord": 0, "deps": [],
     "desc": ".venv = Python 3.11.16 (torch 2.15, OpenCV 5.1, anthropic 2.16); .venv39 preservado; "
             "versões fixadas em requirements.lock.txt. Base byte a byte idêntica; pipeline roda. Destrava a E7."},
    {"id": "d1d4", "titulo": "D1–D4 — definições do juiz", "tag": "D", "status": "parcial",
     "lane": 5, "ord": 1, "deps": ["e1"],
     "desc": "Evidência da base pronta (src/evidencia_definicoes.py): D2 — a v1.0 nunca cronometrou estado "
             "sem ação (0/786); D4 — anotadores independentes: t_pausa igual em só 5%, |Δ| mediana 2,2 s "
             "(mas n_pausa igual em 67%: mesmos eventos, cronômetros diferentes); D1 e D3 não mensuráveis. "
             "Falta a decisão dele/quem fez a v1.0."},
    {"id": "boxmac", "titulo": "BoxMAC — contato com autores", "tag": "Dados", "status": "pendente",
     "lane": 5, "ord": 2, "deps": [],
     "desc": "13 rótulos por frame de boxe profissional (slip/block/guard/duck/clinch casam com "
             "defesa e pausa). Disponibilidade pública não confirmada. Opcional para o E6."},
    {"id": "b12", "titulo": "B1/B2 — limpeza da base", "tag": "B", "status": "parcial",
     "lane": 5, "ord": 3, "deps": ["e0"],
     "desc": "Auditado (src/auditoria_base.py → docs/auditoria_base.md): 10 pares de rounds copiados "
             "marcados na coluna duplicata, 2 lutas partidas pela grafia (luta_id 2 e 3), 16 grupos de "
             "grafia de atleta e 18 de país. Falta a decisão: excluir, corrigir na origem ou manter marcado."},

    # ---- lane 6: Fronteira ----
    {"id": "e6", "titulo": "E6 — modelo temporal (TCN/LSTM)", "tag": "E6", "status": "pendente",
     "lane": 6, "ord": 2, "deps": ["p13", "datasetc", "e5"],
     "desc": "Sobre a pose: ataque/defesa e subcategorias (tipo de golpe, golpe × finta, "
             "bloqueio × esquiva × guarda). Aceite: superar as regras na anotação C."},
    {"id": "e7", "titulo": "E7 — perfil + relatório Claude", "tag": "E7", "status": "parcial",
     "lane": 6, "ord": 3, "deps": ["a1", "e6", "p11", "p15"],
     "desc": "Motor pronto (src/perfil.py → outputs/perfis/*.json + docs/perfis.md): métricas da §5, "
             "percentis vs base (sexo×categoria, sem cópias/outliers), rótulos por regras com evidência — "
             "4 atletas do Pan 2023 já perfis (Edwards p77 em golpes/s → explosivo; La Cruz e Arzola pressão). "
             "Relatório pelo Claude via CLI do Claude Code (assinatura, sem chave) — 4 gerados em docs/perfis/; "
             "faltam as validações de métrica (P11, P15) e a tela de perfil na web antes de confiar no retrato."},
    {"id": "e8b", "titulo": "E8b — on-device (ESP32-S3)", "tag": "E8", "status": "pendente",
     "lane": 6, "ord": 4, "deps": ["e7"],
     "desc": "YOLO quantizado no ESP32-S3 (16 MB flash / 8 MB PSRAM). Futuro — depois do perfil."},
]
