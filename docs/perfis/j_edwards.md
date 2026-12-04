# Relatório de perfil — J Edwards (USA)

> Gerado em 2026-12-03 por Claude Code CLI (`claude -p`, assinatura), a partir de `outputs/perfis/j_edwards.json` (`src/perfil.py`). Os números são do perfil; o modelo só escreveu a leitura. Fonte das anotações: pré-anotação E5.

### Resumo do estilo
J Edwards luta em ritmo alto e em rajadas curtas: 2,456 golpes/s em ataque (percentil 77) e razão trabalho/descanso 2,718 (percentil 86), com 24,887 ataques/min (percentil 69). Passa a maior parte do tempo se deslocando (pct_tempo_deslocamento 62,615; percentil 63), mas encadeia pouco — 1,633 golpes por sequência, 0,666 s cada. O único rótulo automático é "explosivo". Observação: fonte "pré-anotação E5" — os números vêm de regras automáticas, não de juiz humano, então o retrato é preliminar.

### Pontos fortes
- Cadência de soco: 2,456 golpes/s em ataque — percentil 77.
- Volume de trabalho: razão trabalho/descanso 2,718 — percentil 86.

### Padrões e atenção
- Queda no R3: pct_tempo_pausa salta para 26,171 no R3 (5,633 no R1; 3,705 no R2) e a razão trabalho/descanso cai para 0,694 (era 4,849 no R2); n_pausa vai a 16 no R3. Fadiga R1→R3 registrada em 11,765%; a cadência de soco cai de 2,569 (R1) para 2,324 (R3).
- Nenhuma métrica com percentil ficou abaixo da categoria (a menor é pct_tempo_pausa, percentil 40). As demais não têm percentil — sem referência na base.
- O que o rótulo "explosivo" não pega: fintas_por_ataque 0,0 e frac_bloqueio/esquiva/guarda todos 0,0, com trechos de defesa sem ação marcada — ações defensivas não foram registradas. pct_desl_com_direcao 11,051 é baixo: a direção do deslocamento quase não foi medida, não dá para ler mobilidade a partir disso. golpes_com_tipo 0,266 — só parte dos golpes teve o tipo classificado.

### Sugestões de treino
- Resistência de ritmo no 3º round: atacar a pausa que sobe para 26,171% e a razão trabalho/descanso de 0,694 no R3 com sparring de pressão no round final.
- Precisão: pct_acerto médio 4,4 (0,0 no R2) — sem referência na base, mas em valor absoluto é baixo; treinar finalização das sequências.
- Encadeamento: 1,633 golpes por sequência e 0,666 s de duração indicam rajadas curtas; trabalhar combinações mais longas.
