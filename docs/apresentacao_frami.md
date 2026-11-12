# Frami 2.0

**Análise de desempenho no boxe olímpico a partir do vídeo da luta.**

O Frami 2.0 assiste à luta e entrega, para cada atleta e cada round, quanto tempo ele passou se
deslocando, atacando, defendendo e em pausa, quantas ações fez em cada um desses momentos, para
onde se movimentou no ringue e que tipos de golpe usou. Com esses números, ele monta o perfil de
estilo do lutador e o compara com uma base de referência de mais de mil análises de atleta por round, feitas em
competições internacionais.

Basta o vídeo. O atleta não usa sensor, colete eletrônico nem marcador.

---

## 1. O problema que resolvemos

Hoje, a análise tática de uma luta de boxe é feita à mão. Um analista assiste ao vídeo em câmera
lenta (cerca de 8 vezes mais devagar que o tempo real), cronometra cada ação e preenche uma
planilha. Um único round de 3 minutos consome **em torno de 24 minutos por atleta**. Uma luta
completa, com os dois cantos, passa de duas horas de trabalho.

Na prática, isso limita a análise a poucas lutas, sempre com atraso, e torna difícil acompanhar
adversários ou a evolução do próprio atleta ao longo de uma temporada.

O Frami 2.0 nasceu dessa rotina. A versão anterior (1.0) era justamente esse método manual,
aplicado por especialistas a **181 lutas (1.034 análises de atleta por round)** do Pré-Olímpico de 2020, dos Jogos
Pan-Americanos de 2023 e dos Jogos Olímpicos de Paris 2024. A versão 2.0 produz **a mesma
planilha, no mesmo formato, automaticamente**, e usa aquela base manual como referência de
qualidade e de comparação.

---

## 2. Por que usar o Frami 2.0

**Fala a língua de quem já analisa boxe.** A saída é a planilha que comissões técnicas já
conhecem: uma linha por atleta e por round, com tempos e contagens de cada estado. Não há
métrica obscura nem nota de caixa-preta.

**Sem equipamento no atleta.** Funciona com vídeo de transmissão de TV ou gravação própria. Dá
para analisar lutas antigas, adversários e competições onde não há como instrumentar ninguém.

**Comparação com a elite.** Cada número vem acompanhado de onde ele se posiciona na base de
referência (Olimpíadas, Pan-Americano, Pré-Olímpico), separada por sexo e categoria. O técnico
sabe na hora se o volume de ataque do seu atleta está acima ou abaixo do que se vê em
competições internacionais.

**Medição reprodutível.** Todos os tempos e contagens são calculados por regras e modelos
determinísticos: o mesmo vídeo gera sempre o mesmo resultado. A inteligência artificial
generativa entra só depois, para escrever o relatório em texto a partir de números já calculados.
Ela não cria nem altera métricas.

**O especialista continua no controle.** O resultado automático abre no **Modo Juiz**, uma tela
de revisão com o vídeo em câmera lenta e atalhos de teclado. O analista confere, corrige o que
quiser e exporta. O trabalho dele passa de cronometrar tudo para revisar o que a máquina já fez.

**Informação que a análise manual não dava.** Além dos quatro estados clássicos, o Frami mede a
**direção do deslocamento** (frente, trás, esquerda, direita, sempre do ponto de vista do
atleta), separa **golpes de fintas**, separa **bloqueio, esquiva e guarda** e identifica o
**tipo de golpe** (jab, direto, cruzado, gancho, com a mão da frente ou de trás).

**Dados sob controle.** O processamento roda no computador da equipe. Vídeos e planilhas não
saem da máquina; para o relatório em texto, só as métricas numéricas são enviadas ao modelo de
linguagem.

---

## 3. Como o Frami capta os dados

Toda a informação vem do vídeo da luta. O caminho é este:

```
Vídeo da luta
   │
   ├─ 1. Marcação dos rounds ........ o operador indica início e fim de cada round;
   │                                  repetições da TV ficam fora da contagem
   ├─ 2. Leitura do corpo ........... um modelo de pose estima 17 pontos do esqueleto
   │                                  de cada pessoa (ombros, cotovelos, punhos, quadril,
   │                                  joelhos, tornozelos, cabeça), quadro a quadro
   ├─ 3. Quem é quem ................ cada boxeador é identificado pela cor do canto
   │                                  (vermelho ou azul) no colete, no calção e nas luvas;
   │                                  árbitro e plateia são descartados
   ├─ 4. Câmera compensada .......... o movimento da câmera (panorâmica, zoom) é medido
   │                                  pelo fundo e descontado, para que só o movimento
   │                                  real do atleta conte; cortes de câmera são detectados
   ├─ 5. Sinais de movimento ........ velocidade e extensão dos braços, distância até a
   │                                  cabeça do oponente, movimento dos pés e do quadril,
   │                                  distância entre os atletas
   ├─ 6. Classificação .............. cada instante vira deslocamento, ataque, defesa ou
   │                                  pausa; cada golpe recebe tipo e mão
   └─ 7. Consolidação ............... planilha por round + linha do tempo de eventos
```

Todas as medidas de movimento são normalizadas pela largura dos ombros do próprio atleta. Assim,
um atleta perto da câmera e outro longe dela são medidos na mesma escala.

---

## 4. O que o Frami mede

Unidade de análise: **1 atleta × 1 round**. Os quatro estados não se sobrepõem e somam o tempo de
luta do round (cerca de 180 s).

| Estado           | Tempo                                                          | Contagem                                |
| ---------------- | -------------------------------------------------------------- | --------------------------------------- |
| **Deslocamento** | tempo andando pelo ringue sem atacar, procurando abertura      | nº de trechos contínuos de deslocamento |
| **Ataque**       | tempo em ação ofensiva (atacar em movimento conta como ataque) | golpes + fintas                         |
| **Defesa**       | tempo defendendo, inclusive de guarda fechada sob ataque       | bloqueios + esquivas + guarda           |
| **Pausa**        | luta parada + clinch                                           | nº de pausas e clinches                 |

**Detalhamentos:**

- **Ataque:** golpes separados de fintas; golpes por tipo (jab, direto, cruzado, gancho) e por
  mão (da frente ou de trás).
- **Defesa:** bloqueios, esquivas e guarda.
- **Deslocamento:** tempo e número de trechos para frente, para trás, para a esquerda e para a
  direita, sempre do ponto de vista do atleta olhando o adversário. "Circular para a esquerda"
  significa a mesma coisa para os dois cantos, qualquer que seja o lado da câmera.

---

## 5. O que fazemos com os dados

**Planilha por round.** O mesmo layout usado pelos analistas, pronta para abrir em Excel ou
importar em qualquer ferramenta de análise.

**Linha do tempo da luta.** Cada ação tem horário no vídeo. Dá para pular direto para todos os
cruzados de um atleta, ou para todos os momentos em que ele recuou.

**Comparação com a referência.** Cada métrica é posicionada em percentis da base, dentro do
mesmo sexo e categoria.

**Perfil de estilo.** As métricas se combinam em dimensões que o técnico reconhece:

| Dimensão      | O que mostra                                                           |
| ------------- | ---------------------------------------------------------------------- |
| Ritmo         | ações por minuto e divisão do tempo entre os estados                   |
| Explosividade | densidade de golpes dentro de cada ataque, pausas entre ataques        |
| Mobilidade    | quanto se desloca, quanto disso é lateral, para que lado prefere girar |
| Pressão       | quanto avança e quanto recua em relação ao adversário                  |
| Engano        | quanto do ataque é construído com fintas                               |
| Repertório    | uso de jab, direto, cruzado e gancho; uso da mão de trás               |
| Defesa        | preferência por bloqueio, esquiva ou guarda                            |
| Fadiga        | quanto o desempenho muda do 1º para o 3º round                         |

**Relatório em texto.** Um modelo de linguagem lê as métricas e os percentis e escreve, em
português, a leitura de estilo do atleta para a comissão técnica: pontos fortes, padrões e
comparação com a categoria.

---

## 6. Onde esses dados podem ser usados

- **Estudo do adversário.** Antes de uma competição, analisar as últimas lutas do próximo
  oponente: para que lado ele gira, quanto recua, se abre com jab, como cai o ritmo dele no
  3º round.
- **Desenvolvimento do próprio atleta.** Acompanhar luta a luta se o trabalho de treino aparece
  no ringue: mais fintas, mais deslocamento lateral, menos tempo parado.
- **Preparação física.** A queda entre o 1º e o 3º round, medida em cada luta, dá um termômetro
  objetivo de condicionamento específico.
- **Seleções e federações.** Comparar atletas de uma mesma categoria com o padrão olímpico e
  apoiar decisões de convocação e planejamento com dados.
- **Formação de técnicos e analistas.** Mostrar com números e com o vídeo marcado o que separa
  estilos diferentes.
- **Pesquisa científica.** Gerar bases grandes e padronizadas sobre o boxe olímpico, que hoje
  dependem de horas de anotação manual.
- **Mídia e transmissão.** Estatísticas de luta para conteúdo editorial e pós-luta.

### O que a base de referência já mostra

O estudo da base de 181 lutas, feito com a mesma metodologia do software, já traz leituras
úteis para quem treina:

- Um round típico de elite é dominado pelo deslocamento: cerca de **107 s de 180 s** no
  masculino e **105 s** no feminino. O ataque ocupa por volta de **31 a 33 s**.
- O ritmo médio é de **23 ações ofensivas por minuto**, e cada ação dura em torno de meio
  segundo.
- Do 1º para o 3º round, o tempo de pausa e clinch sobe em média **14 s** e o número de ações
  ofensivas cai cerca de **7%**.
- Do Pré-Olímpico de 2020 para o ciclo de Paris, o tempo de ataque por round subiu **6 s** e o
  de defesa, **5 s**, no masculino. A luta ficou mais ativa.
- **Volume não decide luta.** Vencedores e perdedores têm tempos e contagens praticamente
  iguais. O que define o resultado no boxe olímpico é a qualidade e a efetividade, e é por
  isso que a leitura de estilo (como o atleta luta) importa mais que a de volume (quanto ele faz).

---

## 7. Tecnologias integradas

| Camada                             | Tecnologia                                            | Papel                                                                               |
| ---------------------------------- | ----------------------------------------------------- | ----------------------------------------------------------------------------------- |
| Visão computacional                | **YOLO11-pose** (Ultralytics)                         | detecta as pessoas e estima o esqueleto de cada uma                                 |
| Rastreamento                       | **ByteTrack** + identidade por cor do canto           | mantém cada boxeador identificado ao longo da luta                                  |
| Processamento de imagem            | **OpenCV**                                            | estimativa e compensação do movimento da câmera, detecção de cortes, análise de cor |
| Análise de dados                   | **NumPy, pandas, SciPy, statsmodels, scikit-learn**   | sinais de movimento, estatística da base, percentis e agrupamento de estilos        |
| Inteligência artificial generativa | **Claude** (Anthropic)                                | relatório de perfil em português a partir das métricas                              |
| Interface                          | aplicação web em **Flask**                            | análise de vídeos, Modo Juiz, revisão de golpes, exportação                         |
| Referências científicas            | BoxingVI, BoxMAC, Olympic Boxing Punch Classification | bases públicas de golpes e defesas usadas como referência metodológica              |

A interface web roda no computador da equipe e pode ser aberta por outros aparelhos da mesma rede
(um tablet na beira do ringue, por exemplo).

---

## 8. Limitações

Toda ferramenta de análise por vídeo tem limites, e conhecê-los ajuda a tirar o melhor dela.

**Uma câmera, duas dimensões.** O Frami trabalha com o vídeo como ele é: uma imagem plana. Um
movimento na direção da câmera aparece encurtado, e golpes ou braços escondidos atrás do corpo
do adversário ficam parcialmente invisíveis. Ângulos laterais e abertos dão os melhores
resultados; closes e ângulos por trás de um dos atletas reduzem a precisão.

**Feito para o boxe olímpico.** A identificação dos atletas usa as cores dos cantos (vermelho e
azul) e a estrutura de rounds do boxe olímpico. Lutas com uniformes de cores parecidas, ou de
outras modalidades, ficam fora do uso pretendido.

**Melhor no conjunto do que no instante.** A leitura mais confiável é a média de uma luta ou de
várias lutas de um atleta. O número de um round isolado é uma estimativa com margem de alguns
segundos, da mesma natureza da diferença que existe entre dois analistas humanos cronometrando o
mesmo round. Para decisões que dependem de um round específico, a revisão no Modo Juiz é o
caminho recomendado.

**Nem todo golpe tem tipo.** Quando o ângulo da câmera não permite distinguir com segurança um
cruzado de um direto, por exemplo, o golpe é contado como golpe, mas sem tipo. Ele continua
entrando no total de golpes; o repertório reflete só os golpes classificados com confiança.

**Análise pós-luta.** O processamento é feito depois da luta, não ao vivo. O operador marca o
início e o fim de cada round antes da análise, o que também garante que repetições e intervalos
da transmissão fiquem fora da contagem.

**Qualidade do vídeo importa.** Vídeos com baixa resolução, compressão forte, muitos cortes
rápidos ou gráficos cobrindo os atletas reduzem a quantidade de quadros aproveitáveis.

---

## 9. No horizonte

Algumas frentes estão em estudo para as próximas versões. São direções de pesquisa, não
compromissos de entrega: cada uma depende de testes de viabilidade e pode ou não chegar ao
produto.

**Modo ao vivo.** Levar a análise para a luta em andamento: os números de cada round
disponíveis no intervalo, a tempo de o técnico ajustar a estratégia antes do round seguinte. Isso
exige processar o vídeo em tempo real e marcar automaticamente o início e o fim dos rounds.

**Velocidade e mapa de impactos.** Estimar a velocidade dos golpes que acertam o atleta e
registrar onde eles chegaram (cabeça ou corpo, e de que lado). Ao longo de lutas e temporadas,
isso forma um **mapa de impactos recebidos** que pode ser encaminhado à equipe médica, apoiando o
acompanhamento de lesões e a gestão da carga de golpes sofridos.

**Alertas de TKO.** Sinalizar momentos que costumam anteceder uma interrupção por nocaute
técnico: sequências de golpes recebidos sem resposta, queda brusca de mobilidade, perda de
guarda, desequilíbrio. A proposta é chamar a atenção de quem acompanha a luta (equipe médica,
comissão técnica, organização) para um momento que merece um olhar mais atento. A decisão de
interromper continua sendo do árbitro e do médico.

---

## Em resumo

O Frami 2.0 transforma horas de cronometragem manual em uma planilha pronta, revisável e
comparável com a elite do boxe olímpico, a partir de nada além do vídeo da luta. Ele mantém o
formato que analistas e técnicos já conhecem, acrescenta o que a análise manual não conseguia
medir (direção do deslocamento, tipo de golpe, fintas, subtipos de defesa) e traduz tudo em um
perfil de estilo que ajuda a responder a pergunta que importa antes de cada luta: **como esse
atleta luta, e como enfrentá-lo.**
