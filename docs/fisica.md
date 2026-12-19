# Plano da física e da mecânica do jogo

Objetivo: a bola tem que se comportar **como numa mesa de verdade**. Isso inclui o efeito, a puxada, a seguida, a tabela que "abre" ou "fecha" com efeito, a bola que bate na boca da caçapa e não cai, e o arrasto entre bolas (throw).

A base não foi inventada. Vem do **pooltool**, um simulador de bilhar científico e de código aberto, e dos modelos físicos que ele usa (Han 2005, Alciatore, Leckie & Greenspan). Os controles foram pensados a partir dos jogos de sinuca mais elogiados.

---

## 1. Como os bons jogos de sinuca funcionam

| Jogo | O que copiar | O que evitar |
|---|---|---|
| **Virtual Pool** (PC) | A tacada é feita com o **movimento do mouse** (puxa e empurra), e a força vem da velocidade da mão. É a referência de simulação. | Curva de aprendizado alta para quem só quer jogar no bar. |
| **Pure Pool / Pool Nation** (console/PC) | Física elogiada como a mais próxima da real. Câmera atrás do taco. O efeito é escolhido **movendo a ponta do taco** na branca. Vários níveis de ajuda na mira. | — |
| **8 Ball Pool** (celular) | Controle simples: arrastar para mirar, **barra de força**, bolinha de efeito no canto e linha-guia com "bola fantasma". | A física é arcade e a linha-guia é longa demais. Fica fácil e sem graça. |
| **Shooterspool / pooltool** | Física por **eventos** (calcula o instante exato de cada batida). | — |

**Decisão:** o jogo terá **dois modos de controle**, com a mesma física nos dois:
- **Raiz (mouse/PC):** a tacada é feita com o próprio mouse, estilo Virtual Pool.
- **Bar (toque/celular):** barra de força + bolinha de efeito, estilo 8 Ball Pool.

---

## 2. Arquitetura da física

```
game/src/fisica/
  constantes.ts      medidas da mesa, das bolas e coeficientes de atrito
  tipos.ts           Bola, Estado (parada | girando | rolando | deslizando), Mesa, Evento
  movimento.ts       equações exatas de cada estado (posição, velocidade e giro no tempo t)
  tacada.ts          taco → velocidade e giro iniciais da branca (com squirt)
  colisaoBola.ts     bola × bola (elástica + throw por atrito)
  colisaoTabela.ts   bola × tabela (modelo de Han 2005)
  cacapa.ts          bocas (arcos) + boca da caçapa + queda
  simulador.ts       laço principal: avança até tudo parar e devolve a "história" da jogada
  *.test.ts          testes automáticos de cada efeito real
```

**Física 2D, visual 3D.** As bolas andam sobre o pano (plano X-Y). A altura só entra no impacto com a tabela e no pulo. O Three.js apenas **desenha** o resultado.

**Simulação separada da tela.** O simulador calcula a jogada inteira e devolve uma lista de quadros e eventos (batidas e caçapas). Com isso ganhamos três coisas:
- **Replay** da jogada de graça.
- **IA** que testa milhares de tacadas sem desenhar nada.
- **Determinismo**: a mesma tacada sempre dá o mesmo resultado, o que é essencial para multiplayer online no futuro.

### Passo de tempo
- **Fase 1 (escolhida):** passo fixo de **1 ms** com **detecção contínua**. Dentro do passo, calculamos o instante exato em que duas bolas se tocam, para nenhuma bola atravessar outra. Com 8 bolas, uma jogada de 10 s custa cerca de 10 mil passos, o que é instantâneo no navegador. É simples e robusto.
- **Fase 2 (se precisar):** motor **por eventos**, como o pooltool. Ele resolve analiticamente o próximo evento (batida ou mudança de estado) e pula direto até ele. É mais preciso, porém mais complexo, porque envolve resolver equações de 4º grau.

---

## 3. Modelos físicos

### 3.1 Estados da bola (pooltool / Leckie & Greenspan)
| Estado | O que acontece | Equação-chave |
|---|---|---|
| **Deslizando** | Logo após a tacada ou a batida, a bola escorrega no pano | o deslize u diminui a `7/2 · μs · g`; passa a rolar em `t = 2/7 · |u₀| / (μs·g)` |
| **Rolando** | Rola sem escorregar (`v = ω × R`) | desacelera com `μr · g` |
| **Girando** | Parada no lugar, mas girando em torno do eixo vertical (efeito lateral residual) | `ωz` cai com `5·μsp·g / (2R)` |
| **Parada** | — | — |

Na fase de deslize, o atrito com o pano é o que **curva a trajetória** (massé leve) e o que faz a **puxada** e a **seguida** funcionarem.

### 3.2 Tacada (Alciatore, prova técnica A-30, usada no pooltool)
Entradas: velocidade do taco `V0`, direção `φ`, inclinação do taco `θ` e ponto de contato na branca `(a, b)`, que define o efeito lateral e o alto/baixo.
- `v = 2·V0 / (1 + m/M + k/I)`, com `I = 2/5·R²`, e `k` dependendo de `a`, `b` e `θ`.
- O giro `ω` sai do mesmo impulso. Bater embaixo dá **puxada**, em cima dá **seguida**, do lado dá **efeito**.
- **Squirt**: com efeito lateral, a branca sai alguns graus desviada da linha do taco, como na vida real. A intensidade é ajustável.
- **Miscue** (taco espirrar): acontece se o ponto de contato passar de ~0,5 R do centro. O jogo mostra o limite na bolinha de efeito.

### 3.3 Bola × bola
- Colisão **elástica** com restituição `e_b = 0,95`.
- **Throw**: o atrito entre as bolas desvia a bola atingida 1–5° (é por isso que "corte fino com efeito" muda o ângulo). Modelo do atrito de Alciatore, que depende da velocidade relativa: `μ = a + b·e^(−c·v)`. Os valores vão ser **calibrados** nos testes.
- Na sinuca brasileira as bolas têm cores diferentes. A regra decide o que vale; a física só informa **qual bola foi tocada primeiro**.

### 3.4 Bola × tabela (Han 2005)
- A borracha toca a bola **acima do centro** (cerca de 64% do diâmetro). Por isso o efeito muda o ângulo de saída e a bola pode "subir" um pouco.
- Restituição `e_c = 0,85` e atrito `f_c = 0,2`, ambos ajustáveis.
- O modelo trata dois casos: bola que **agarra** e bola que **escorrega** na borracha.

### 3.5 Caçapas
- A tabela é dividida em **18 segmentos retos** mais as **bocas (arcos)** de cada caçapa. A bola pode bater na boca, "chacoalhar" e sair.
- Cada caçapa é um círculo. A bola cai quando o centro dela entra no círculo **abaixo da altura da boca**.
- A queda é animada: a bola cai e balança dentro da **rede de crochê**.

---

## 4. Valores iniciais (pooltool, padrão "pool")

| Parâmetro | Valor | Observação |
|---|---|---|
| Massa da bola `m` | 0,170 kg | |
| Raio da bola `R` | 28,6 mm (Ø 57,2) | ❓ bola de bar brasileira costuma ter Ø 50–54 mm (e a branca às vezes maior). **Configurável.** |
| Atrito de deslize `μs` | 0,2 | |
| Atrito de rolamento `μr` | 0,01 | define até onde a bola anda |
| Atrito de giro `μsp` | 0,444·R | |
| Restituição bola × bola `e_b` | 0,95 | |
| Restituição bola × tabela `e_c` | 0,85 | |
| Atrito bola × tabela `f_c` | 0,2 | |
| Altura da tabela | 0,64 × diâmetro | |
| Gravidade `g` | 9,81 m/s² | |
| Área de jogo (mesa de bar) | 2,20 × 1,10 m | ❓ confirmar com uma mesa real |
| Boca da caçapa de canto / meio | ~11,8 cm / ~13,7 cm | pooltool (mesa de 7 pés); ajustar para mesa de bar |

> Esses números são **ponto de partida**. A etapa de calibragem (seção 6) ajusta tudo até as tacadas baterem com o comportamento real.

---

## 5. Mecânica de jogo (controles e câmera)

**Mira**
- Mover o mouse gira o taco em volta da branca. Segurar `Shift` dá mira fina (10× mais lenta).
- **Ajuda de mira por nível:**
  - **Fácil:** linha até a bola, "bola fantasma" e direção que as duas bolas vão seguir.
  - **Médio:** linha só até a bola e bola fantasma.
  - **Raiz:** nenhuma linha, como no bar.

**Força e tacada**
- **Modo Raiz:** segura o botão, puxa o mouse para trás (o taco recua) e empurra para frente. A velocidade da mão é a força.
- **Modo Bar:** barra de força com arrasto, como no celular.

**Efeito e inclinação**
- Uma bolinha branca no canto da tela, onde se clica o ponto de contato. Um limite vermelho mostra a área de miscue.
- Inclinação do taco (para massé e pulo) liberada só depois, no modo avançado.

**Câmera**
- **Mira:** atrás do taco, baixa.
- **Mesa:** de cima, para planejar.
- **Acompanhar:** segue a branca e muda para a bola da vez quando ela vai para a caçapa.
- **Câmera lenta** automática em bola decisiva e bola que bate na boca da caçapa.

**Sensação ("game feel")**
- O som da batida depende da força do impacto.
- Pó de giz azul quando o taco bate.
- Leve tremida da câmera na tacada forte.

---

## 6. Como vamos validar ("a física está certa?")

Testes automáticos que reproduzem fenômenos conhecidos do bilhar real (Dr. Dave Alciatore, *The Illustrated Principles of Pool and Billiards*):

| Teste | Resultado esperado |
|---|---|
| Tacada seca (stop shot) em choque frontal | a branca **para** no lugar |
| **Regra dos 90°** | branca sem giro (stun) sai a 90° da bola atingida |
| **Regra dos 30°** | branca rolando em meia-bola desvia ~30° |
| Seguida / puxada | a branca segue / volta, com distância proporcional ao efeito |
| Efeito na tabela | o ângulo de saída "abre" ou "fecha" conforme o lado do efeito |
| Throw em corte | desvio de 1–5° da bola atingida |
| Bola rolando até parar | distância coerente com o pano (μr) |
| Energia | nunca aumenta depois de uma batida |
| Determinismo | a mesma tacada dá exatamente o mesmo resultado |

Além disso, haverá uma **tela de debug 2D** (vista de cima) com vetores de velocidade e giro, para ajustar os valores "no olho" com você.

---

## 7. Ordem de construção

1. Constantes, tipos e estados da bola (com testes).
2. Tacada (sem squirt) e bola andando sozinha até parar.
3. Bola × bola, depois throw.
4. Bola × tabela (Han).
5. Caçapas e bocas.
6. Tela de debug 2D + calibragem com a tabela de testes.
7. Liga no 3D (Etapa 3): taco, mira, câmera, controles.
8. Squirt, miscue, câmera lenta, sons por impacto.

---

Fontes: [pooltool — documentação](https://pooltool.readthedocs.io/en/latest/) · [pooltool — teoria da física](https://ekiefl.github.io/2020/04/24/pooltool-theory/) · [pooltool — algoritmo por eventos](https://ekiefl.github.io/2020/12/20/pooltool-alg/) · [pooltool — especificação de mesas](https://pooltool.readthedocs.io/en/latest/resources/table_specs.html) · [pooltool — parâmetros das bolas (código)](https://github.com/ekiefl/pooltool/blob/main/pooltool/objects/ball/params.py) · [pooltool — modelo da tacada (código)](https://github.com/ekiefl/pooltool/blob/main/pooltool/physics/resolve/stick_ball/instantaneous_point/__init__.py) · [Dr. Dave Alciatore — provas técnicas](https://billiards.colostate.edu/technical_proofs/) · [Review — Pure Pool](https://www.psu.com/reviews/pure-pool-review-simulated-pool-at-its-best) · [Review — Pool Nation FX](https://cogconnected.com/review/pool-nation-fx/) · [Review — Virtual Pool HD](https://www.pocketgamer.com/virtual-pool-hd/review/)
