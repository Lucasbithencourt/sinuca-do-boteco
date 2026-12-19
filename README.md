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
blender/scripts/   scripts que constroem o bar (boteco.py), a mesa (mesa.py) e os objetos (objetos.py)
blender/texturas/  texturas CC0 do Poly Haven (ver CREDITOS.md) e texturas geradas
blender/renders/   renders de prévia do cenário
game/              código do jogo (Three.js)
docs/              regras, referências de arte e decisões
```

## Status
✅ Etapa 0 — fundação · ✅ Boteco v1 — cenário detalhado no Blender com texturas CC0 do Poly Haven.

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
