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
blender/scripts/   scripts que constroem o bar, a mesa e os objetos no Blender
blender/renders/   renders de prévia do cenário
game/              código do jogo (Three.js)
docs/              regras, referências de arte e decisões
```

## Status
✅ Etapa 0 — fundação: greybox do boteco gerado no Blender e carregado no jogo.

▶️ **Jogar:** https://lucasbithencourt.github.io/sinuca-do-boteco/

![Greybox do boteco renderizado no Blender](blender/renders/greybox.png)

## Rodar no computador
```bash
cd game && npm install && npm run dev
```

## Regerar a cena do Blender
```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python blender/scripts/boteco_greybox.py
```
