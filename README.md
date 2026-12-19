# 🎱 Sinuca do Boteco

Jogo de **sinuca brasileira** em 3D, jogável no navegador, ambientado num boteco brasileiro cheio de detalhes.

- **Cenário e modelos:** Blender 5.2 (gerados por scripts Python em `blender/scripts/`)
- **Jogo:** TypeScript + Three.js, com motor de física próprio para sinuca
- **Regras:** sinuca brasileira — bola da vez, tacada de castigo, faltas de 7 pontos

## Documentos
- [Plano do projeto, etapa por etapa](PLANO.md)
- [Regras da sinuca brasileira](docs/regras.md)
- [Modalidades regionais e regra da casa](docs/modalidades.md)
- [Plano da física e da mecânica](docs/fisica.md)
- [Arte do boteco e plano de refinamento](docs/arte.md)

## Estrutura
```
blender/scripts/   scripts que constroem o bar (boteco.py), a mesa (mesa.py) e os objetos (objetos.py);
                   personagens.py (sapo e pinguim: esqueleto, animações e acessórios) e mesa_tradicional.py
blender/texturas/  texturas CC0 do Poly Haven (ver CREDITOS.md) e texturas geradas
blender/renders/   renders de prévia do cenário
game/              código do jogo (Three.js)
docs/              regras, referências de arte e decisões
```

## Status
✅ Etapa 0 — fundação · ✅ Boteco v1 — cenário detalhado no Blender com texturas CC0 do Poly Haven.
✅ Personagens — sapo e pinguim animados (parado, mirando, tacada, comemorando, lamentando, andando),
com cores, chapéu, boné, óculos, bigode, palito, corrente e chinelo trocáveis no botão **Personalizar**.
✅ Mesa personalizável — modelo do boteco ou tradicional, cor do pano, madeira e redes, e uma imagem PNG no pano.

▶️ **Jogar:** https://lucasbithencourt.github.io/sinuca-do-boteco/

![Boteco renderizado no Blender](blender/renders/boteco_geral.png)
![Vista de mira](blender/renders/boteco_mira.png)

## Rodar no computador
```bash
cd game && npm install && npm run dev
```

## Regerar a cena do Blender
```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python blender/scripts/boteco.py
```
Personagens e mesa tradicional (precisam dos modelos originais do Sketchfab em `blender/modelos_originais/`):
```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python blender/scripts/personagens.py -- sapo pinguim
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python blender/scripts/mesa_tradicional.py
```

## Créditos
Sapo de Huanart, pinguim de cvbtruong e mesa tradicional de fizyman (Sketchfab, CC-BY 4.0) — ver [CREDITOS.md](CREDITOS.md).
