# Relatório de perfil — Keno Marley (Brasil)

> Gerado em 2026-12-03 por Claude Code CLI (`claude -p`, assinatura), a partir de `outputs/perfis/keno_marley.json` (`src/perfil.py`). Os números são do perfil; o modelo só escreveu a leitura. Fonte das anotações: pré-anotação E5.

*Retrato preliminar: todos os números vêm da pré-anotação E5 (regras automáticas, não de juiz humano), e há vários trechos de ataque/defesa "sem ação marcada" nos rounds. Trate como hipótese a confirmar em vídeo.*

### Resumo do estilo
Keno ocupa o round atacando: 20,13% do tempo em ataque (percentil 78) e volume acima da mediana (23,7 ataques/min e 71 ataques, ambos percentil 62). Quando ataca, porém, a densidade de golpes é baixa — 1,995 golpe/s em ataque (percentil 22) — e defende pouco (6,09% do tempo em defesa, percentil 29). Sustenta o ritmo até o fim: golpes/min vão de 24,3 (R1) a 25,0 (R3), com fadiga_r1_r3_pct de apenas 4,11%. Nenhum rótulo de estilo foi disparado, então a classificação automática ficou vazia.

### Pontos fortes
- **Pressão por tempo de ataque:** 20,13% do round em ataque — percentil 78; sustentado por 23,7 ataques/min (percentil 62).
- **Não cai no 3º round:** fadiga_r1_r3_pct 4,11% — golpes/min 24,3 (R1) → 25,0 (R3) e ataques/min 24,3 → 25,3.
- **Acerto cresce na luta:** pct_acerto 8,0 (R1) → 4,3 (R2) → 25,9 (R3) — sem referência na base, mas a curva sobe.

### Padrões e atenção
- **Densidade de golpe baixa e caindo:** golpes_por_s_ataque 1,995 (percentil 22), de 2,25 (R1) para 1,69 (R3); as sequências alongam (0,74s → 0,94s) com menos golpe por segundo.
- **Defesa abaixo da categoria e decrescente:** pct_tempo_defesa 6,09% (percentil 29), n_defesa percentil 33; defesa_por_ataque 0,425 (R1) → 0,276 (R3). Bloqueio, esquiva e guarda todos 0,0 — tipos não capturados.
- **Deslocamento:** pct_tempo_deslocamento 54% mas percentil 25; pct_desl_com_direcao só 12,07% — a direção do deslocamento quase não foi medida, então não dá para ler mobilidade por esse dado.
- **Pausa alta e rótulos vazios:** n_pausa percentil 76, pct_tempo_pausa 19,7% (percentil 69); nenhuma regra de estilo acionada.

### Sugestões de treino
- **Rajadas de alta frequência:** golpes_por_s_ataque cai de 2,25 para 1,69 (percentil 22) — treinar sequências curtas e densas para segurar golpes/s no R3.
- **Resposta defensiva no fim:** defesa_por_ataque despenca de 0,425 para 0,276 e pct_tempo_defesa está em percentil 29 — reforçar defesa, sobretudo no 3º round.
- **Precisão cedo:** pct_acerto 8,0 e 4,3 nos dois primeiros rounds — trabalhar seleção de golpe no início para não depender do R3 (25,9).
