# Auditoria da base MHdS

Gerado por `python src/auditoria_base.py` (B1/B2 de `validacoes_pendentes.md`). Base: 786 linhas, 132 lutas (`luta_id` heurístico).

## B1 — rounds copiados: 10 par(es), 19 linhas marcadas

Coluna `duplicata` no CSV aponta a outra ponta. A direção original → cópia é a ordem na planilha (não dá para saber qual foi colada em qual). Decisão pendente (B1): excluir, corrigir na planilha original ou manter marcado.

| Original | Cópia | Mesma luta? |
|---|---|---|
| Olimpiadas 2024 · Final · Pesado · Jalolov R2 | Olimpiadas 2024 · Final · Pesado · Jalolov R3 | sim |
| Olimpiadas 2024 · Quartas · Super Mosca · Dusmatov R2 | Olimpiadas 2024 · Quartas · Pesado · Khyzhniak R1 | **não** |
| Olimpiadas 2024 · Quartas · Super Mosca · Dusmatov R3 | Olimpiadas 2024 · Quartas · Pesado · Khyzhniak R2 | **não** |
| Olimpiadas 2024 · Quartas · Pesado · Ghadfa R2 | Olimpiadas 2024 · Quartas · Pesado · Chaloyan R1 | sim |
| Olimpiadas 2024 · Oitavas · Super Leve · Hasanov R3 | Olimpiadas 2024 · Oitavas · Super Leve · Lai Chu R1 | **não** |
| Olimpiadas 2024 · Oitavas · Super Leve · Uulu R3 | Olimpiadas 2024 · Oitavas · Pesado · Congo Chala R1 | **não** |
| Olimpiadas 2024 · Quartas · Pesado · Boltaev R3 | Olimpiadas 2024 · Quartas · Pesado · Jack R1 | sim |
| Olimpiadas 2024 · Semifinal · Super Pena · Esra R1 | Olimpiadas 2024 · Oitavas · Leve · Ezpinoza R1 | **não** |
| Olimpiadas 2024 · Oitavas · Leve · Shadrina R2 | Olimpiadas 2024 · Oitavas · Leve · Thin hi la R2 | sim |
| Olimpiadas 2024 · Semifinal · Super Pena · Esra R1 | Olimpiadas 2024 · Oitavas · Leve · Heijnjen R1 | **não** |

## B2 — lutas com ≠ 6 linhas ou rounds/atletas fora do esperado: 2 de 132

| luta_id | Competição · fase · categoria | Linhas | Rounds | Atletas | Problema |
|---|---|---|---|---|---|
| 2 | Olimpiadas 2024 · Final · Pesado | 3 | 1,2,3 | Alfonso / Lazizbek | 3 linhas |
| 3 | Olimpiadas 2024 · Final · Pesado | 3 | 1,2,3 | Lazizbek / Mundyk | 3 linhas |

### Candidatos a fusão (mesma competição + fase + categoria, nomes que casam, lado com ≠ 6 linhas): 1

| luta_ids | Rounds | Tipo | Nomes que casam (similaridade) |
|---|---|---|---|
| 2 + 3 | 1,2,3 + 1,2,3 | rounds repetidos (grafia do nome) | Lazizbek ~ Lazizbek (1.00) |

## Grafias provavelmente diferentes do mesmo atleta: 16 grupo(s)

Similaridade ≥ 0.84; serve de insumo para a limpeza (revisão humana).

| Variantes (linhas na base · país) |
|---|
| Harvey (30 · Holanda/USA/Usa) · J Harvey (6 · EUA) |
| Uulu (18 · Cazaquistão/Kazaquistão) · UuLu (12 · Quirguistão) |
| Keno Marley (12 · Brasil) · K Marley (6 · Brasil) · Marley (6 · Irlanda) |
| Bia Ferreira (12 · Brasil) · Bea Ferreira (6 · Brasil) |
| Boltaev (6 · Tijiquistão) · Booltaev (6 · Tadijiquistão) · Doltaev (6 · Tadijiquistão) |
| Easash (12 · Jordania/Jordânia) · Eashash (6 · Jordania) |
| La Cruz (12 · Cuba) · J la Cruz (6 · Cuba) |
| Abdulaev (6 · Uzbequistão) · Abdulayyev (6 · Azerbaijão) |
| Castillo (6 · Equador) · J castillo (6 · Equador) |
| Chimenya (6 · Zamibia) · Chimeyba (6 · Zamibia) |
| Edwards (6 · USA) · J Edwards (6 · USA) |
| Kovac (6 · Hungria) · Kovacs (6 · Hungria) |
| L do Nascimento (6 · Brasil) · L do nascimento (6 · Brasil) |
| Moindze (6 · França) · Moinzde (6 · França) |
| Sanford (6 · Canada) · W Sanford (6 · Canada) |
| Thin Hi la (6 · China) · Thin hi la (6 · Vietnã) |

## Grafias de país: 18 grupo(s)

Mesma regra de similaridade aplicada a `pais` e `pais_oponente`; padronizar ajuda a agrupar por atleta (o país é um dos sinais de que duas grafias são a mesma pessoa).

| Variantes (linhas na base) |
|---|
| Uzbequistão (87) · Ubezquistão (6) |
| USA (66) · Usa (6) |
| Kazaquistão (54) · Cazaquistão (12) |
| Austrália (24) · Australia (12) |
| Irlanda (30) · irlanda (6) |
| Bulgaria (24) · Bulgária (6) |
| Jordania (18) · Jordânia (12) |
| México (18) · Mexico (12) |
| Panamá (18) · Panama (12) |
| Tadijiquistão (12) · Tijiquistão (12) · Tajiquistão (6) |
| Algeria (6) · Algélia (6) · Algéria (6) · Argélia (6) |
| Turquia (12) · Turquisa (6) · turquia (6) |
| Alemanhã (12) · Alemanha (6) |
| Armenia (6) · Armênia (6) · Romenia (6) |
| Grã Bretanha (12) · Grã bretanha (6) |
| Itália (12) · Italia (6) |
| Ucrânia (6) · Ukrania (6) · Ukrânia (6) |
| Coreia do Norte (6) · Coreia do norte (6) |

---
*Resumo: B1: 10 par(es) de cópia · B2: 2 lutas irregulares, 1 candidato(s) a fusão · grafias: 16 de atleta, 18 de país*
