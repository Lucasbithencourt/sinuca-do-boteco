# 🎱 Sinuca do Boteco — Plano do Projeto

> Jogo de sinuca 3D no navegador, com física realista e ambientado num **boteco brasileiro** cheio de detalhes.
> Este documento é a nossa "linha de raciocínio": vamos seguir etapa por etapa, e cada etapa só termina quando o **critério de pronto** dela estiver cumprido.

---

## 1. Visão geral

| Item | Decisão |
|---|---|
| Cenário e modelos 3D | **Blender 5.2** — todo o bar, a mesa, as bolas e os objetos são feitos no Blender |
| Jogo (motor) | **TypeScript + Three.js** (3D/WebGL) + **Vite** — carrega os modelos do Blender e roda no navegador |
| Física | **Motor próprio**, feito sob medida para sinuca (motores genéricos como Cannon/Rapier não simulam bem efeito, deslize e tabela) |
| Plataforma | Navegador (desktop primeiro, celular depois) — abre por link, fácil de compartilhar |
| Hospedagem | GitHub (código + arquivos .blend) + GitHub Pages (jogo jogável por link) |

### Por que Blender + Three.js (e não só Blender)?
O Blender é a melhor ferramenta gratuita para **modelar, texturizar e iluminar** o boteco, mas ele **não tem mais motor de jogo** (o "Blender Game Engine" foi removido na versão 2.80). Por isso:
- **Blender** = estúdio de arte: modela o bar, cria os materiais e "assa" (bake) a iluminação nas texturas, para o cenário ficar bonito e leve.
- **Three.js** = o jogo: carrega o cenário exportado do Blender (formato **glTF/.glb**) e cuida de física, controles, regras e som.
- Resultado: visual de Blender, jogável por **link** no navegador de qualquer pessoa.

Alternativas avaliadas:
| Opção | Prós | Contras |
|---|---|---|
| **Blender → Three.js (escolhida)** | Abre por link, leve, controle total da física | Programação toda em código |
| Blender → Godot 4 | Editor visual de jogo, exporta para web e PC | Mais uma ferramenta para aprender; web export mais pesado |
| UPBGE (fork do Blender com motor de jogo) | Tudo dentro do Blender | Projeto pequeno, só roda no PC, difícil de compartilhar |

### Como eu vou usar o Blender
O Blender aceita **scripts em Python**. Eu escrevo scripts (`blender/scripts/*.py`) que constroem cada parte do bar automaticamente, e rodo o Blender por linha de comando para gerar o `.blend` e exportar o `.glb`. Vantagens:
- Cada objeto é **reproduzível e versionado** no GitHub — dá pra ajustar medida, cor ou desgaste mudando um número.
- Você pode abrir o `.blend` no Blender a qualquer momento, mexer à mão, e eu continuo a partir dali.
- Eu gero **renders de prévia** de cada etapa do cenário para você aprovar antes de ir pro jogo.

### Por que física própria?
Na sinuca o que importa é o comportamento da bola: **deslizar → rolar**, **efeito (inglês)**, **puxada / seguida**, rebote na tabela que muda com o efeito, e o "arrasto" entre duas bolas (throw). Isso é tudo 2D sobre o pano (com a altura só para visual), e um motor dedicado é mais preciso, mais leve e mais fácil de afinar.

---

## 2. Decisões em aberto (precisamos combinar)

1. ✅ **Modo de jogo: Sinuca brasileira** (decidido) — 7 bolas coloridas valendo de 1 a 7 pontos + bola branca, com "bola da vez", tacada de castigo e faltas de 7 pontos. Rascunho completo em [`docs/regras.md`](docs/regras.md), com alguns pontos ainda a confirmar.
   - ➕ **Outras modalidades regionais**: Mata-Mata, Bola 8 de bar, Par ou Ímpar (regra carioca), Carioquinha 4×4, Bolinho e Bicolor, além de um **editor de "regra da casa"**. Ver [`docs/modalidades.md`](docs/modalidades.md).
   - ❓ Falta você descrever a **posição das bolas da sinuquinha carioca** que você conhece.
2. **Cor do pano**: verde clássico ou vermelho/azul de "mesa de ficha"?
3. **Adversário**: 2 jogadores no mesmo computador primeiro, IA depois?

---

## 3. Etapas

### Etapa 0 — Fundação do projeto ✅ (concluída em 19/12/2026)
- Repositório no GitHub, estrutura de pastas, Vite + TypeScript + Three.js.
- Deploy automático no GitHub Pages (cada atualização vira link jogável).
- ✅ **Pronto quando:** abrir o link e ver uma cena 3D vazia rodando.

### Etapa 1 — Referência visual do boteco (bíblia de arte)
> 📘 Referências e plano de refinamento: [`docs/arte.md`](docs/arte.md)
Antes de modelar qualquer coisa, montar o documento de arte `docs/arte.md` com:
- **Paleta**: verde-garrafa, amarelo-mostarda, vermelho-cadeira-de-plástico, madeira escura, luz quente de lâmpada incandescente contra luz fria de fluorescente.
- **Materiais**: azulejo meia-parede, ladrilho hidráulico no chão, fórmica do balcão, madeira envernizada da mesa, metal oxidado da porta de aço.
- **Lista de props (objetos de cena)** — ver seção 4.
- ✅ **Pronto quando:** tivermos paleta, lista de objetos priorizada e planta baixa do bar.

### Etapa 2 — Motor de física (o coração do jogo)
> 📘 Plano detalhado: [`docs/fisica.md`](docs/fisica.md)
Feito e testado **isolado**, numa visão de cima em 2D, antes do 3D.
- Passo de tempo fixo (120 Hz) com sub-passos → sem bola atravessando outra.
- Estados da bola: **deslizando**, **rolando**, **girando parada**, **parada**.
- Atrito de deslize (~0,2), atrito de rolamento (~0,01), atrito de giro no pano.
- Colisão bola–bola com perda de energia (~0,95) e **throw** (arrasto por atrito).
- Tabela com borracha (restituição ~0,75) e efeito alterando o ângulo de saída.
- Caçapas com "bocas" (as quinas das tabelas) — bola pode bater na boca e não cair.
- Tacada: ponto de contato na branca (alto/baixo/lado) → velocidade + giro iniciais.
- **Testes automatizados** para cada caso (choque frontal, ângulo de 30°, puxada, seguida, efeito na tabela).
- ✅ **Pronto quando:** os testes passam e as tacadas "parecem certas" na visão 2D de debug.

### Etapa 3 — Mesa, bolas, taco (Blender) e controles em 3D
- Mesa modelada no Blender com medidas reais de mesa de bar (proporção 2:1), caçapas com rede/couro.
- Bolas com material brilhante (clearcoat) e numeração.
- Taco com animação de recuo e tacada.
- Câmera orbital em volta da mesa + câmera de mira atrás da branca.
- Controles: mirar (mouse), força (arrastar/segurar), ponto de efeito na branca (mini-HUD).
- Linha-guia de mira (opcional, como "modo fácil").
- ✅ **Pronto quando:** dá para jogar uma partida "livre" encaçapando tudo.

### Etapa 4 — Regras e interface
- Regras da **sinuca brasileira** ([`docs/regras.md`](docs/regras.md)): saída tocando a vermelha, bola da vez, tacada de continuação, tacada de castigo anunciada, bolas que voltam à marca, faltas de 7 pontos, branca na mão na meia-lua, fim antecipado por diferença de pontos.
- Motor de regras **modular**: cada modalidade ([`docs/modalidades.md`](docs/modalidades.md)) é um conjunto de opções, então dá para adicionar regras regionais sem reescrever o jogo.
- Placar estilo **lousa de giz** e textos em português.
- Menus: jogar, regras, opções.
- ✅ **Pronto quando:** dá para jogar uma partida completa entre 2 pessoas sem bugs de regra.

### Etapa 5 — O boteco no Blender (cenário detalhado)
Feito em camadas, dentro do Blender, para não perder detalhe:
1. **Greybox**: paredes, balcão, mesa e porta só em blocos, em escala real (metros), para acertar proporção e enquadramento.
2. **Modelagem** dos objetos principais (seção 4) — do maior ao menor, cada um num script/coleção própria.
3. **Materiais PBR** (azulejo, ladrilho, madeira, fórmica, ferrugem, desgaste) com nós de shader procedurais.
4. **Iluminação**: luminária pendente verde sobre a mesa como luz principal, sombras suaves, cantos mais escuros. Render de prévia no **Cycles**.
5. **Bake**: "assar" luz e sombra nas texturas (lightmaps) para o jogo rodar leve no navegador com cara de render.
6. **Exportar** para `.glb` (com compressão Draco/KTX2) e carregar no Three.js.
7. **Vida** (no jogo): ventilador girando, TV de tubo piscando, letreiro neon, poeira na luz.
- ✅ **Pronto quando:** o render do Blender e o print do jogo parecem um boteco real, e a mesa continua sendo o foco.

> 💡 A **mesa, bolas e taco** também saem do Blender (Etapa 3), mas a física usa as medidas oficiais em código, não a malha 3D.

### Etapa 6 — Som
- Batida de bola em bola, bola na tabela, bola caindo na caçapa (e rolando dentro dela), giz no taco.
- Ambiente: conversa abafada, copo de vidro americano, rádio tocando samba/pagode instrumental (música própria/livre).
- ✅ **Pronto quando:** de olho fechado dá pra "ouvir" o bar e a jogada.

### Etapa 7 — Polimento (game feel)
- Câmera que acompanha a jogada, câmera lenta na bola decisiva.
- Pó de giz azul ao bater, vibração leve na tacada forte.
- Replay da última jogada.
- ✅ **Pronto quando:** testarmos com outras pessoas e a sensação for boa.

### Etapa 8 — Adversário com IA
- IA que escolhe a melhor tacada simulando com o próprio motor de física, com níveis (iniciante, freguês, dono da mesa).
- ✅ **Pronto quando:** a IA difícil ganha de nós na maioria das vezes.

### Etapa 9 — Desempenho, celular e lançamento
- 60 FPS em notebook comum, controles de toque, qualidade gráfica ajustável.
- ✅ **Pronto quando:** roda liso no celular e o link está pronto para divulgar.

---

## 4. Lista de detalhes do boteco

**Estrutura**
- Azulejo até meia parede (branco com faixa verde ou estampa portuguesa azul) e parede pintada acima, descascando.
- Piso de ladrilho hidráulico gasto, com marcas de cadeira.
- Porta de aço de enrolar meio aberta, mostrando a rua à noite.
- Ventilador de teto e lâmpada fluorescente tremendo.

**Balcão e bebidas**
- Balcão de fórmica/madeira com tampo de granito.
- Estufa de salgados (coxinha, pastel, kibe, ovo colorido).
- Prateleira com garrafas de cachaça, licor e conhaque (rótulos inventados).
- Geladeira vertical de bebidas iluminada.
- Engradados de cerveja empilhados, copos americanos, bolacha de chope.
- Pote de amendoim, porta-guardanapo de metal, palito de dente.

**Área da sinuca**
- Mesa de sinuca de madeira, estilo **mesa de ficha** (com o cofrinho de moedas).
- Luminária pendente de vidro verde (ou de lata) bem baixa sobre a mesa.
- Suporte de tacos na parede, giz azul na borda da mesa.
- Lousa de giz para o placar.

**Mesas e clima**
- Mesas e cadeiras de plástico vermelhas/amarelas.
- TV de tubo no alto passando futebol (imagem própria).
- Flâmula de time (time inventado), calendário de parede, santinho atrás do balcão.
- Plaquinhas: "FIADO SÓ AMANHÃ", "PROIBIDO SENTAR NA MESA DE SINUCA", tabela de preços em lousa.
- Letreiro neon na janela, caixa de som pendurada.

> ⚠️ Sem marcas reais (cervejas, times, emissoras): tudo com nomes e rótulos inventados, para podermos publicar sem problema.

---

## 5. Ferramentas e skills que vamos usar

| Para quê | Ferramenta |
|---|---|
| Modelagem, materiais, luz e bake | **Blender 5.2** controlado por scripts Python (`bpy`) |
| Formato de troca | glTF 2.0 / `.glb` |
| Jogo e render em tempo real | Three.js (WebGL), pós-processamento (bloom, SSAO) |
| Física | Motor próprio em TypeScript + testes com Vitest |
| Cenário 3D (opcional) | Plugin **Mojulo 3D Studio** (design de interiores; exporta para Blender) |
| Playtest e game feel (opcional) | Plugin **MakeGames Studio** (precisa do app para Mac) |
| Efeitos sonoros | Skill de efeitos sonoros (ElevenLabs) — gera sons sob medida |
| Texturas/imagens | Geração de imagem (consome créditos — sempre pedimos antes) |
| Versões e deploy | Git + GitHub + GitHub Pages |

---

## 6. Como vamos trabalhar
1. Uma etapa por vez, nesta ordem.
2. Ao terminar cada etapa: **commit no GitHub + link jogável atualizado + print/vídeo** para você avaliar.
3. Só passamos para a próxima etapa depois do seu "ok".
