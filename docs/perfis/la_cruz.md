# Relatório de perfil — La Cruz (Cuba)

> Gerado em 2026-12-03 por Claude Code CLI (`claude -p`, assinatura), a partir de `outputs/perfis/la_cruz.json` (`src/perfil.py`). Os números são do perfil; o modelo só escreveu a leitura. Fonte das anotações: pré-anotação E5.

> **Retrato preliminar.** Os números vêm da pré-anotação E5, ou seja, das regras automáticas. Nenhum juiz humano revisou. A base é uma luta só (Final do Panamericano 2023 contra Keno Marley), com 3 rounds.

### Resumo do estilo
La Cruz ataca no volume médio da categoria: 22,222 ataques/min (percentil 52) e 17,302% do tempo em ataque (percentil 52). Ele pausa mais que a maioria, com 11 pausas por round (percentil 76) e 19,894% do tempo parado (percentil 69). Ele se desloca pouco: 55,333 deslocamentos por round (percentil 28) e 56,013% do tempo em deslocamento (percentil 29). Os ataques são curtos, com 1,534 golpes e 0,713 s por sequência (sem referência na base).

### Pontos fortes
- **Volume mantido até o fim:** 24,667 ataques/min no R1 e no R3. A variação do R1 ao R3 é de 0,0%.
- **R3 é o round mais ativo:** razão trabalho/descanso de 1,167 e 20,056% do tempo em ataque.
- Nenhuma métrica com percentil passa de 70 a favor dele. A única acima disso é n_pausa (percentil 76), e muitas pausas não contam como ponto forte.

### Padrões e atenção
- **O R2 cai:** os ataques/min vão de 24,667 para 17,333, com 43,0 s de pausa e razão trabalho/descanso de 0,543. A variação de 0,0% do R1 ao R3 esconde essa queda.
- **Abaixo da categoria:** nº de deslocamentos (percentil 28) e % do tempo em deslocamento (percentil 29).
- **O rótulo "pressão" tem pouca base:** ele vem de 59,273% dos deslocamentos para frente. Só 10,65% dos deslocamentos têm direção medida, então não dá para tirar conclusões sobre a mobilidade dele.
- **Lacunas da anotação:**
  - Só 20,1% dos golpes têm tipo marcado (golpes_com_tipo 0,201).
  - Bloqueio, esquiva e guarda aparecem zerados. Os rounds tiveram 9, 3 e 7 trechos de defesa sem ação marcada, então o tipo de defesa não foi medido.
  - O acerto médio é de 14,4% (R1 0,0%, R2 27,8%, R3 15,4%), sem referência na base.

### Sugestões de treino
- **Ritmo no meio da luta:** fazer rounds com meta de razão trabalho/descanso no nível do R1 (1,015). No R2 ela caiu para 0,543, com 43,0 s de pausa.
- **Sequências mais longas:** ele dá 1,534 golpes por sequência e 2,152 golpes/s em ataque (percentil 41). Treinar combinações em manopla e acompanhar se o número de golpes por sequência sobe.
- **Fintas:** nos três rounds foram 0,0 fintas por ataque. Antes de mudar o treino, confirmar no vídeo, porque a anotação é automática. Se o zero se confirmar, trabalhar finta antes da entrada.
