# Fontes dos vídeos

Vídeos usados no desenvolvimento e na validação. Ficam em `data/lutas/`, **fora do git**, e são
usados só para pesquisa acadêmica: não são redistribuídos.

Desde 2026-11-27, o modo juiz baixa pelo link (campo "cole o link de uma luta no YouTube") ou pelo
terminal, em H.264 + AAC até 720p. Ao lado de cada vídeo fica `<nome>.fonte.json`, com link,
título, canal e data do download, para preencher a tabela abaixo.

```bash
brew install yt-dlp ffmpeg          # uma vez; quando o YouTube mudar: brew upgrade yt-dlp
python src/youtube.py "<url>" --nome <nome>   # → data/lutas/<nome>.mp4 (+ .fonte.json)
```

Os vídeos da tabela de 2026-10-29 foram baixados antes disso, em 360p (formato 18, cliente
`android`). Esse comando parou de funcionar (o YouTube passou a exigir token desse cliente), e o
`yt-dlp` do `.venv` ficou preso em 2025.10 porque as versões novas não rodam no Python 3.9. Por
isso o Frami usa o `yt-dlp` do Homebrew.

| Arquivo | Luta | Fonte | Na base MHdS? | Baixado em |
|---|---|---|---|---|
| `pan2023_final_92kg_lacruz_x_keno.mp4` | Julio César La Cruz (CUB, vermelho) × Keno Marley Machado (BRA, azul) — final Pan 2023 | [YouTube — Taylor O'Higgins](https://www.youtube.com/watch?v=wgjC2AgAdjs) (gravação da transmissão Panam Sports, 14:55) | Sim — `luta_id` 94 ("Keno Marley × La Cruz", Final) | 2026-10-29 |
| `pan2023_semi_92mais_edwards_x_arzola.mp4` | Joshua Edwards (USA, azul) × Fernando Arzola (CUB, vermelho) — semifinal Pan 2023 | [YouTube — Coach Malone](https://www.youtube.com/watch?v=zkKh8YdM6DE) (gravação da transmissão Panam Sports, 16:28) | Sim — `luta_id` 92 ("S Arzola × J Edwards", Semifinal) | 2026-10-29 |
| `tokyo2020_final_75kg_oficial.mp4` | Oleksandr Khyzhniak (UKR, vermelho) × Hebert Sousa (BRA, azul) — final 75 kg, Tóquio 2020 | [YouTube — Olympic Games (canal oficial)](https://www.youtube.com/watch?v=8NBCegWPABY) (28:49, inclui repetições e cerimônia) | Não — usado para testar identidade, cortes e repetições | 2026-10-29 |
| `../olympic.mp4` | Joshua Edwards × Diego Lenzi — oitavas, Paris 2024 (highlight) | YouTube — Glamtera Visuals (highlight de 2:50) | Sim (`luta_id` 31), mas é **resumo com cortes**: serve para golpes, não para tempos de round | antes de 2026-10-18 |
| `paris2024_final_66kg_khelif_x_yang.mp4` | Imane Khelif (ALG) × Yang Liu (CHN) — final 66 kg feminino, Paris 2024 | [YouTube — La Gazette du Fennec](https://www.youtube.com/watch?v=W-N52Jvv9SY) (14:15, 720p, H.264) | Sim — `luta_id` 97 ("Khelif × Yang L", F Pesado) | 2026-12-03 |
| `paris2024_final_71kg_muydinkhujaev_x_verde.mp4` | Asadkhuja Muydinkhujaev (UZB) × Marco Verde (MEX) — final 71 kg, Paris 2024 | [YouTube — 2K Philippines](https://www.youtube.com/watch?v=pv5cuSqFg4A) (11:44, **480p** — única resolução desse upload; H.264) | Sim — `luta_id` 1 ("Marco Alonso × Mundyk", M Médio): a base chama Marco Verde de "Marco Alonso" e Muydinkhujaev de "Mundyk" | 2026-12-03 |

As duas finais de Paris ainda **não estão em `src/lutas.py`**: falta marcar o início de cada round (modo juiz) para rodar a E5 e o P11 nelas.

## Candidatos ainda não baixados

- **Paris 2024: o canal oficial "Olympic Games" só tem os replays de Tóquio 2020 no YouTube**
  (procurei pelas 6 finais da base em 2026-12-03 — Jalolov, Li Qian, Khyzhniak, Dusmatov, Oumiha,
  Khalokov: nada de Paris inteiro no YouTube). Os replays de Paris ficam no VOD de olympics.com,
  fora do alcance do `youtube.py` (só aceita links do YouTube, por desenho). O que existe de Paris
  completo são uploads de imprensa e de torcedores, luta a luta — buscar pelo nome dos dois atletas
  + "finale"/"final". Um upload de 42 min do Verde × Muydinkhujaev em 720p
  ([yUdyE4qjqio](https://www.youtube.com/watch?v=yUdyE4qjqio)) foi descartado: ~1 GB de cerimônia
  para uma luta que o YOLO vê em 640 de qualquer forma.
- [Panam Sports — "BOXEO | Finales Santiago 2023"](https://www.youtube.com/watch?v=XJLyzU8NciU)
  (canal oficial, 1:05:37). Falta conferir quais finais da base ele contém inteiras.
- Canal Taylor O'Higgins: muitas lutas amadoras completas (Pan 2023, qualificatórios 2024),
  com a transmissão original.

## Observações sobre as transmissões

- **Dentro do round não há repetições**: a transmissão só alterna câmeras ao vivo. Repetições,
  closes do corner, torcida e placar aparecem no intervalo entre rounds e depois da luta
  (verificado no round 1 de La Cruz × Keno). Por isso, marcar início e fim do round basta para o
  relógio, e um corte de câmera dentro do round não é tempo perdido.
- O gráfico no canto inferior esquerdo (Pan 2023) mostra o cronômetro oficial do round. No
  futuro, lê-lo pode marcar início e fim automaticamente.
- O ringue do Pan 2023 é azul e a comissão técnica de Cuba veste vermelho; a arquibancada de
  Tóquio é vermelha. A identidade por cor (E3) mede a cor só no corpo do atleta por isso.
