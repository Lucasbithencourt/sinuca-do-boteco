# Bíblia de arte — Boteco raiz

Referência: duas fotos de bares brasileiros reais enviadas pelo Lucas (não publicadas no repositório). Este documento descreve o que vamos reproduzir.

## O que define o "boteco raiz" nas fotos

### Mesa de sinuca (o foco)
- **Estilo A — mesa de salão (foto 2):** madeira **mogno escuro** envernizado, tabelas pretas, pernas quadradas grossas com **losango em relevo**, pé de borracha preto, **redes de crochê branco com franja** penduradas nas 6 caçapas, plaquinha branca do fabricante na saia.
- **Estilo B — mesa de ficha (foto 1):** madeira clara (laminado mel), **cantoneiras de alumínio** nas quinas, adesivos/plaquinhas de patrocinador na saia, pernas quadradas retas, **engradados plásticos azuis** guardados embaixo da mesa.
- Pano **verde-bandeira** vivo, bolas da sinuca brasileira (vermelha, azul, etc.).

### Chão e paredes
- **Porcelanato bege claro** brilhante (60 × 60 cm), rejunte claro, com reflexo das luzes. Na foto 1, cerâmica com desenho em diagonal.
- Paredes pintadas de **azul-claro** (foto 2) ou bege (foto 1), com **azulejo branco 20 × 20** na área da cozinha/pia.
- **Forro de PVC** branco em réguas.
- **Eletrodutos aparentes** (canos cinza) subindo a parede, caixinhas de tomada, fios.

### Balcão e prateleiras
- Balcão com frente em **laminado de madeira** e filete branco, tampo escuro.
- **Banquetas de madeira** de assento redondo na frente do balcão.
- Prateleiras lotadas de **garrafas** (cachaça, conhaque, licores, vinho), com rótulos coloridos variados.
- **Estufa de vidro** de salgados, aquecedor/chaleira de **inox**, potes de vidro (ovo, amendoim, bala).
- **Geladeira expositora** vertical com porta de vidro, cheia de latas e garrafas.
- Prateleira metálica de mercadinho (foto 1) com produtos de limpeza, salgadinhos e biscoitos.

### Área da sinuca
- **Porta-tacos** altos de madeira com fundo verde, tacos em pé.
- **Relógio de parede** redondo, **quadro branco** para placar, **caixa de som** preta na parede.
- Mesas e cadeiras de **plástico** (azul / vermelho), lixeira amarela.

### Placas e papéis (texto próprio, sem marcas reais)
- "CAIXA — FAÇA SEU PEDIDO AQUI", "FIADO SÓ AMANHÃ", "PROIBIDO SENTAR NA MESA", "FICHA R$ 2,00", calendário de parede.

## Paleta
| Uso | Cor |
|---|---|
| Pano | verde-bandeira `#0f7a3e` |
| Mogno | `#4a1f12` → `#6b2e1a` |
| Laminado mel | `#c58a4a` |
| Parede | azul-claro `#8fb3cf` |
| Porcelanato | bege `#d9c9b0` |
| Plástico | azul `#1d5fb8`, vermelho `#c8231d`, amarelo `#f2c21b` |
| Luz | fluorescente fria no teto + luz quente sobre a mesa |

## Regras de arte
1. Nada de marca real (cerveja, refrigerante, cachaça, time). Rótulos e placas inventados.
2. A mesa é sempre o objeto mais detalhado e mais iluminado.
3. Bagunça organizada: objetos levemente tortos, desalinhados, gastos — nada perfeito.
4. Escala real em metros; mesa de bar com área de jogo de 2,20 × 1,10 m.

---

# Plano de refinamento do visual

O greybox da Etapa 0 ficou "cru": tudo é caixa lisa, de cor chapada, e não há objetos pequenos. Para chegar no nível das fotos, vamos atacar 5 frentes, nesta ordem.

## 1. Texturas e materiais (o que mais muda a cara)
O greybox usa só cor lisa. O boteco real tem **porcelanato com rejunte e reflexo**, **veio de madeira**, **pano com textura de feltro**, **parede com manchas e descascado** e **forro de PVC em réguas**.
- **Opção A — texturas reais gratuitas (recomendada):** fotos de materiais com licença **CC0** (uso livre, inclusive comercial) do [Poly Haven](https://polyhaven.com/textures) e do [ambientCG](https://ambientcg.com/), com mapas de cor, rugosidade e relevo. É a maior melhoria visual possível. *Precisa do seu ok para baixar os arquivos.*
- **Opção B — texturas geradas por código** no Blender (Python): totalmente nossas, mas menos realistas.
- **Opção C — texturas por IA** (geração de imagem): consome créditos; só para placas e rótulos específicos.
- Os materiais procedurais são "assados" em imagens (bake), para o jogo no navegador ficar igual ao Blender.

## 2. A mesa (o herói da cena)
Modelar com nível de detalhe de produto:
- Tabelas com **perfil chanfrado** (bevel) e borrachas com o perfil real.
- **Caçapas recortadas de verdade** (booleanas), com as bocas.
- **Losangos (diamantes)** de marcação nas tabelas.
- **Redes de crochê** com franja (malha com modificador *wireframe*), que balançam quando a bola cai.
- Pernas grossas com **losango em relevo** e pé de borracha.
- Plaquinha do fabricante (inventado) e o cofre de ficha.
- Duas versões: **mogno escuro** (foto 2) e **mesa de ficha clara com cantoneira de alumínio** (foto 1). O jogador escolhe.

## 3. Kit de objetos do boteco
Cada objeto é um script reutilizável, com variações aleatórias de tamanho, cor e inclinação, para nada ficar repetido:
- **Garrafas** por perfil torneado (cachaça, conhaque, licor, vinho, long neck, 600 ml), com rótulos coloridos inventados e cerca de 150 por prateleira.
- **Engradados plásticos** azuis e vermelhos, com divisórias e garrafas âmbar.
- **Cadeiras e mesas de plástico** (modelo bistrô), **banquetas de madeira** de assento redondo.
- **Geladeira expositora** com porta de vidro, latas e garrafas.
- **Estufa de salgados** com coxinha, pastel e kibe, **aquecedor de inox**, potes de vidro com ovo colorido e amendoim.
- **Porta-tacos** alto de fundo verde, com tacos; **relógio**, **quadro branco**, **caixa de som**, **lixeira amarela**, **ventilador**.
- **Eletrodutos aparentes**, tomadas e fios; **luminárias tubulares** no forro.
- **Placas** com texto em 3D: "CAIXA", "FIADO SÓ AMANHÃ", "PROIBIDO SENTAR NA MESA", "FICHA R$ 2,00", calendário.
- Alternativa para acelerar: modelos **CC0** prontos do Poly Haven (cadeiras, garrafas, objetos de cozinha), adaptados ao estilo. Também *precisa do seu ok para baixar*.

## 4. Layout (planta do bar)
Seguir a foto 2 como base:
- Balcão em L no fundo à esquerda, com prateleiras de garrafas atrás.
- Mesa de sinuca no centro e porta-tacos na parede do fundo.
- Mesas de plástico à direita e cozinha azulejada ao fundo.
- Porta de aço de frente para a rua.
- A câmera de mira sempre enquadra pedaços do bar ao fundo.

## 5. Luz e acabamento
- Luz principal **quente sobre a mesa**, fluorescentes **frias no forro** e cantos mais escuros.
- **Bake de iluminação** (lightmaps) no Blender, para o jogo ter sombra e luz "de render" rodando leve.
- No jogo: **reflexo no porcelanato**, leve *bloom* nas lâmpadas e *ambient occlusion* nos cantos.

## Critério de pronto
Colocar lado a lado o **render do Blender**, o **print do jogo** e a **foto de referência**. Só aprovamos quando você olhar e disser "isso é boteco".
