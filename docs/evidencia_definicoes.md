# Evidência na base para as definições D1–D4

Gerado por `python src/evidencia_definicoes.py`. A base da v1.0 registra só o total de cada estado (sem subtipo, sem direção), mas o padrão do que foi anotado informa as decisões em aberto em `validacoes_pendentes.md`.

## D1 — guarda conta como 1 ação em n_defesa?

**Não mensurável pela base**: a v1.0 só tem o total de ações defensivas. É pergunta para quem fez a v1.0.

## D2 — pode haver trecho de defesa (ou outro estado) sem ação marcada?

Em 786 linhas da base:

| Estado | Tempo > 0 com contagem 0 | Contagem > 0 com tempo 0 |
|---|---|---|
| deslocamento | 0 | 0 |
| ataque | 0 | 0 |
| defesa | 0 | 0 |
| clinch | 0 | 0 |
| pausa | 0 | 1 |

**Leitura:** nenhum round da base tem defesa sem ação: a v1.0 sempre marcou ao menos uma ação quando cronometrou defesa.

## D3 — mudança de direção dentro de um deslocamento conta 1 ou 2?

A base não tem direção (coluna nova da v2.0), então não decide. Vale a inferência já verificada no plano: 1 deslocamento = trecho contínuo (n_deslocamento ≤ soma das outras ações + 1 em 786/786 rounds) — o que sustenta contar **1** deslocamento e 1 para cada direção, como está implementado.

## D4 — pausa e repetição são iguais para os dois atletas da mesma luta × round?

390 lutas × round com exatamente 2 atletas comparados. Se o anotador copiasse a pausa de um atleta para o outro, os campos seriam idênticos:

| Campo | Rounds com valor idêntico nos 2 atletas | % |
|---|---|---|
| t_pausa | 21 | 5% |
| t_clinch | 34 | 9% |
| t_pausa_v2 | 11 | 3% |
| t_total | 2 | 1% |
| n_pausa | 262 | 67% |
| n_clinch | 143 | 37% |

- Os **6 campos todos iguais** nos dois atletas: 1 rounds (0%).
- |Δ t_pausa| entre os atletas do mesmo round: mediana **2.2 s**, p90 **7.9 s**.
- Por competição: Olimpiadas 2024: 15/291 com t_pausa igual (5%); Panamericano 2023: 6/99 com t_pausa igual (6%).
- **As contagens batem muito mais que os tempos**: n_pausa igual em 262 rounds (67%), n_clinch em 143 (37%). Os dois lados da mesma luta veem os mesmos eventos de parada; o que diverge é o **cronômetro** de cada anotador (|Δ t_pausa| mediana 2.2 s, p90 7.9 s por round). Esse é o ruído que a V2 vai medir formalmente — e o erro da E5 em pausa (~15 s por round nas 2 lutas do Pan) fica **acima** dele: confirma o P10 como prioridade.

**Leitura:** o anotador da v1.0 anotava cada atleta de forma independente — as pausas divergem de atleta para atleta no mesmo round (é ruído de anotação, e é o que define o teto de precisão da V2). Manter independente (como hoje) reproduz a v1.0; copiar a pausa do outro atleta seria *mais* correto que a base, mas muda o processo e a comparação fica contra uma referência que não fez isso.

---
*Resumo: D2: defesa sem ação em 0 rounds · D4: 1/390 rounds com pausa idêntica nos 2 atletas, |Δ t_pausa| mediana 2.2 s*
