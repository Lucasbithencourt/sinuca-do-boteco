"""
Boteco raiz — cena completa.

Gera:
  - blender/boteco.blend                 (abrir no Blender)
  - game/public/models/boteco.glb        (cena que o jogo carrega)
  - blender/renders/boteco_*.png         (prévias renderizadas)

Rodar da raiz do projeto:
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python blender/scripts/boteco.py

Opções (variáveis de ambiente):
  RENDER=0   pula os renders de prévia (só exporta)

Origem: centro do pano da mesa, no chão. Z para cima. Medidas em metros.
"MARCA_*" são marcadores que o jogo lê para posicionar luzes e câmera.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import bpy  # noqa: E402

import materiais  # noqa: E402
import mesa  # noqa: E402
import objetos as O  # noqa: E402
import texturas as T  # noqa: E402
import util as U  # noqa: E402

PI = math.pi
SAIDA_BLEND = os.path.join(U.RAIZ, "blender", "boteco.blend")
SAIDA_GLB = os.path.join(U.RAIZ, "game", "public", "models", "boteco.glb")
PASTA_RENDER = os.path.join(U.RAIZ, "blender", "renders")

# --- Sala -------------------------------------------------------------------
X0, X1 = -3.3, 5.7     # parede esquerda / direita
Y0, Y1 = -2.9, 4.1     # parede da frente (porta) / do fundo
Z_TETO = 3.0
PAREDE = 0.15
PORTA_X, PORTA_L, PORTA_H, PORTA_ABERTA = 2.7, 3.0, 2.7, 1.75

bpy.ops.wm.read_factory_settings(use_empty=True)
cena = bpy.context.scene
cena.unit_settings.system = "METRIC"

tex = {"azulejo": T.azulejo(), "tv": T.tela_tv(), "rotulos": T.rotulos()}
M = materiais.criar(tex)


def grupo(nome, objs):
    """Junta uma lista de objetos num só, com nome."""
    objs = [o for o in objs if o]
    return U.juntar(objs, nome) if len(objs) > 1 else (objs[0] if objs else None)


# =============================================================================
# 1. ESTRUTURA: piso, paredes, forro, rodapé, porta de aço e rua
# =============================================================================
c_est = U.colecao("Estrutura")
W, D = X1 - X0, Y1 - Y0
CX, CY = (X0 + X1) / 2, (Y0 + Y1) / 2

U.caixa("Piso", (W, D, 0.02), (CX, CY, -0.01), M["piso"], c_est, uv=1.2)
U.caixa("Forro", (W, D, 0.02), (CX, CY, Z_TETO + 0.01), M["forro"], c_est, uv=1.0)

paredes = [
    U.caixa("Parede_Fundo", (W + 2 * PAREDE, PAREDE, Z_TETO), (CX, Y1 + PAREDE / 2, Z_TETO / 2),
            M["parede"], c_est, uv=2.0),
    U.caixa("Parede_Esq", (PAREDE, D, Z_TETO), (X0 - PAREDE / 2, CY, Z_TETO / 2), M["parede"],
            c_est, uv=2.0),
    U.caixa("Parede_Dir", (PAREDE, D, Z_TETO), (X1 + PAREDE / 2, CY, Z_TETO / 2), M["parede"],
            c_est, uv=2.0),
]
esq = (PORTA_X - PORTA_L / 2) - X0
dir_ = X1 - (PORTA_X + PORTA_L / 2)
paredes += [
    U.caixa("Parede_Frente_A", (esq, PAREDE, Z_TETO), (X0 + esq / 2, Y0 - PAREDE / 2, Z_TETO / 2),
            M["parede"], c_est, uv=2.0),
    U.caixa("Parede_Frente_B", (dir_, PAREDE, Z_TETO), (X1 - dir_ / 2, Y0 - PAREDE / 2,
            Z_TETO / 2), M["parede"], c_est, uv=2.0),
    U.caixa("Parede_Frente_Verga", (PORTA_L, PAREDE, Z_TETO - PORTA_H),
            (PORTA_X, Y0 - PAREDE / 2, PORTA_H + (Z_TETO - PORTA_H) / 2), M["parede"], c_est,
            uv=2.0),
]
grupo("Paredes", paredes)

# rodapé cerâmico em volta da sala
rod = []
for nome, tam, pos in [
    ("F", (W, 0.012, 0.08), (CX, Y1 - 0.006, 0.04)),
    ("E", (0.012, D, 0.08), (X0 + 0.006, CY, 0.04)),
    ("D", (0.012, D, 0.08), (X1 - 0.006, CY, 0.04)),
    ("A", (esq, 0.012, 0.08), (X0 + esq / 2, Y0 + 0.006, 0.04)),
    ("B", (dir_, 0.012, 0.08), (X1 - dir_ / 2, Y0 + 0.006, 0.04)),
]:
    rod.append(U.caixa(f"Rodape_{nome}", tam, pos, M["piso"], c_est, uv=1.2))
grupo("Rodape", rod)

# cozinha azulejada no fundo à direita (como na foto 2)
COZ_X0 = 3.7
U.caixa("Azulejo_Cozinha", (X1 - COZ_X0, 0.01, 2.2), ((COZ_X0 + X1) / 2, Y1 - 0.005, 1.1),
        M["azulejo"], c_est, uv=0.8)
U.caixa("Azulejo_Cozinha_Lado", (0.01, 1.4, 2.2), (X1 - 0.005, Y1 - 0.7, 1.1), M["azulejo"],
        c_est, uv=0.8)
pia = [U.caixa("Pia_Gabinete", (1.6, 0.55, 0.85), (4.85, Y1 - 0.3, 0.425), M["plastico_branco"],
               c_est, chanfro=0.005),
       U.caixa("Pia_Tampo", (1.65, 0.6, 0.03), (4.85, Y1 - 0.3, 0.865), M["inox"], c_est),
       U.caixa("Pia_Cuba", (0.5, 0.38, 0.02), (4.6, Y1 - 0.3, 0.872), M["metal_preto"], c_est),
       U.cilindro("Pia_Torneira", 0.012, 0.25, (4.6, Y1 - 0.08, 1.0), M["cromado"], c_est,
                  vert=10)]
grupo("Pia", pia)

# porta de aço meio aberta + rua à noite
c_rua = U.colecao("Rua")
porta = U.caixa("Porta_Aco", (PORTA_L, 0.04, PORTA_H - PORTA_ABERTA),
                (PORTA_X, Y0 - 0.08, PORTA_ABERTA + (PORTA_H - PORTA_ABERTA) / 2), M["porta_aco"],
                c_rua)
U.aplicar_transform(porta)
U.uv_mundo(porta, 1.5, giro=PI / 2)
grupo("Porta", [porta,
                U.caixa("Porta_Rolo", (PORTA_L + 0.1, 0.32, 0.32), (PORTA_X, Y0 - 0.1, PORTA_H + 0.16),
                        M["porta_aco"], c_rua, chanfro=0.02),
                U.caixa("Porta_Trilho_E", (0.05, 0.06, PORTA_H), (PORTA_X - PORTA_L / 2, Y0 - 0.08,
                        PORTA_H / 2), M["metal_preto"], c_rua),
                U.caixa("Porta_Trilho_D", (0.05, 0.06, PORTA_H), (PORTA_X + PORTA_L / 2, Y0 - 0.08,
                        PORTA_H / 2), M["metal_preto"], c_rua)])
U.caixa("Calcada", (8, 4, 0.12), (PORTA_X, Y0 - 2.2, -0.06), M["calcada"], c_rua, uv=1.5)
U.caixa("Rua_Fundo", (14, 0.1, 6), (PORTA_X, Y0 - 5.0, 2.5), M["noite"], c_rua)

# =============================================================================
# 2. MESA DE SINUCA, bolas, taco, giz e luminária
# =============================================================================
c_mesa = U.colecao("Mesa")
mesa.construir(c_mesa, M)
c_bolas = U.colecao("Bolas")
mesa.bolas(c_bolas, M)
mesa.taco("Taco_Mesa", 1.45, (-0.15, -0.95, mesa.TOPO + 0.013), (0, PI / 2, 0.25), M, c_mesa)
U.caixa("Giz", (0.022, 0.022, 0.02), (1.05, -0.66, mesa.TOPO + 0.01), M["giz_azul"], c_mesa,
        rot=(0, 0, 0.4), chanfro=0.002)
O.luminaria_mesa((0, 0, 1.78), M, c_mesa, Z_TETO)

# =============================================================================
# 3. BALCÃO, prateleiras de garrafas e banquetas (fundo à esquerda)
# =============================================================================
c_bar = U.colecao("Balcao")
BAL_X0, BAL_X1, BAL_Y = -3.25, 0.3, 2.75
O.balcao(BAL_X0, BAL_X1, BAL_Y, M, c_bar)
# balcão de trás encostado na parede
grupo("Balcao_Tras", [
    U.caixa("BT_Corpo", (BAL_X1 - BAL_X0 - 0.1, 0.45, 0.9), ((BAL_X0 + BAL_X1) / 2, Y1 - 0.225, 0.45),
            M["balcao_frente"], c_bar, uv=1.0),
    U.caixa("BT_Tampo", (BAL_X1 - BAL_X0 - 0.1, 0.48, 0.03), ((BAL_X0 + BAL_X1) / 2, Y1 - 0.24, 0.915),
            M["granito"], c_bar, uv=1.0)])

garrafas = []
for k, z in enumerate((1.30, 1.68, 2.06)):
    O.prateleira(BAL_X0 + 0.05, BAL_X1 - 0.15, Y1, z, 0.26, M, c_bar)
    garrafas += O.fileira_garrafas(BAL_X0 + 0.1, BAL_X1 - 0.2, Y1 - 0.13, z + 0.0125, M, c_bar)
# garrafas no balcão de trás
garrafas += O.fileira_garrafas(BAL_X0 + 0.2, -1.4, Y1 - 0.25, 0.93, M, c_bar)
grupo("Garrafas", garrafas)

itens = []
itens += O.estufa((-1.05, BAL_Y + 0.3, 1.06), M, c_bar)
itens += O.pote((-2.3, BAL_Y + 0.25, 1.06), "ovo", M, c_bar)
itens += O.pote((-2.1, BAL_Y + 0.3, 1.06), "amendoim", M, c_bar)
itens += O.pote((-1.9, BAL_Y + 0.25, 1.06), "bala", M, c_bar)
itens += O.aquecedor((-0.6, Y1 - 0.25, 0.93), M, c_bar)
itens += O.placa("Placa_Caixa", ["CAIXA", "FAÇA SEU PEDIDO AQUI"], (-2.85, BAL_Y + 0.12, 1.22),
                 0, (0.5, 0.3), "amarelo_placa", "tinta_preta", M, c_bar)
grupo("Balcao_Itens", itens)

banq = []
for x in (-2.7, -2.0, -1.3, -0.6):
    banq += O.banqueta((x + U.rng.uniform(-0.05, 0.05), BAL_Y - 0.35, 0), M, c_bar)
grupo("Banquetas", banq)

# letreiro do bar e placas do fundo
O.placa("Letreiro_Bar", ["BAR DO TONHO"], (-1.45, Y1 - 0.01, 2.68), 0, (1.6, 0.32),
        "tinta_vermelha", "placa_branca", M, c_bar, tam_txt=0.17)
O.placa("Placa_Fiado", ["FIADO", "SÓ AMANHÃ"], (0.62, Y1 - 0.01, 2.35), 0, (0.55, 0.34),
        "amarelo_placa", "tinta_vermelha", M, c_bar)

# =============================================================================
# 4. GELADEIRAS, PORTA-TACOS, RELÓGIO (parede do fundo, centro/direita)
# =============================================================================
c_fundo = U.colecao("Fundo")
O.geladeira_expositora((0.8, Y1 - 0.36, 0), 0, M, c_fundo, "BEBIDA GELADA")
O.geladeira_expositora((1.55, Y1 - 0.36, 0), 0, M, c_fundo, "CERVEJA")
O.porta_tacos((2.45, Y1 - 0.075, 0), 0, M, c_fundo, mesa.taco)
O.porta_tacos((3.1, Y1 - 0.075, 0), 0, M, c_fundo, mesa.taco)
O.relogio((2.78, Y1 - 0.03, 2.35), 0, M, c_fundo)
O.caixa_som((-3.05, Y1 - 0.2, 2.6), 0.5, M, c_fundo)
O.caixa_som((X1 - 0.2, Y0 + 0.25, 2.6), -PI / 2 - 0.5, M, c_fundo)

# =============================================================================
# 5. SALÃO: mesas e cadeiras de plástico, TV, quadro, lixeira (lado direito)
# =============================================================================
c_salao = U.colecao("Salao")
salao = []
for (mx, my), cor in [((4.45, -1.55), "plastico_azul"), ((4.55, 0.65), "plastico_azul")]:
    salao += O.mesa_plastica((mx, my, 0), U.rng.uniform(-0.1, 0.1), cor, M, c_salao)
    for k, (dx, dy, r) in enumerate([(-0.55, 0, -PI / 2), (0.55, 0, PI / 2), (0, 0.55, PI),
                                     (0, -0.55, 0)]):
        if k == 1 and my > 0:
            continue
        cor_cad = "plastico_vermelho" if (k + int(mx)) % 2 else "plastico_azul"
        salao += O.cadeira_plastica((mx + dx + U.rng.uniform(-0.05, 0.05),
                                     my + dy + U.rng.uniform(-0.05, 0.05), 0),
                                    r + U.rng.uniform(-0.25, 0.25), cor_cad, M, c_salao)
    salao += [O.garrafa("seiscentos", (mx + 0.1, my - 0.05, 0.7275), M, c_salao),
              U.cilindro("Copo", 0.03, 0.09, (mx - 0.08, my + 0.06, 0.773), M["vidro"], c_salao,
                         vert=12)]
grupo("Salao_Mobilia", salao)
O.tv_tubo((X1 - 0.45, -0.4, 2.3), -PI / 2, M, c_salao)
O.quadro_branco((X1 - 0.015, 2.05, 1.65), -PI / 2, M, c_salao)
O.lixeira((X1 - 0.3, 3.0, 0), M, c_salao)
O.ventilador((3.3, -0.6, Z_TETO), M, c_salao)
O.ventilador((-1.6, 1.0, Z_TETO), M, c_salao)

# =============================================================================
# 6. PAREDE ESQUERDA: gôndola de mercadinho, placas, calendário, engradados
# =============================================================================
c_esq = U.colecao("Esquerda")
O.gondola((X0 + 0.2, -1.4, 0), PI / 2, M, c_esq)
O.placa("Placa_Proibido", ["PROIBIDO SENTAR", "NA MESA DE SINUCA"], (X0 + 0.01, 0.45, 1.75),
        PI / 2, (0.62, 0.28), "placa_branca", "tinta_vermelha", M, c_esq)
O.calendario((X0 + 0.01, 1.35, 1.6), PI / 2, M, c_esq)
O.placa("Placa_Ficha", ["FICHA DA SINUCA", "R$ 2,00"], (X0 + 0.01, -0.35, 1.75), PI / 2,
        (0.5, 0.26), "amarelo_placa", "tinta_preta", M, c_esq)
eng = []
eng += O.engradado((X0 + 0.32, Y0 + 0.3, 0.0), "plastico_azul", M, c_esq, 0.05)
eng += O.engradado((X0 + 0.32, Y0 + 0.3, 0.285), "plastico_azul", M, c_esq, -0.03)
eng += O.engradado((X0 + 0.34, Y0 + 0.3, 0.57), "plastico_vermelho", M, c_esq, 0.08, cheio=False)
eng += O.engradado((X0 + 0.9, Y0 + 0.28, 0.0), "plastico_vermelho", M, c_esq, -0.1)
eng += O.engradado((0.62, BAL_Y + 0.25, 0.0), "plastico_azul", M, c_esq, PI / 2)
eng += O.engradado((0.62, BAL_Y + 0.25, 0.285), "plastico_azul", M, c_esq, PI / 2 + 0.06)
grupo("Engradados", eng)

# =============================================================================
# 7. INSTALAÇÃO ELÉTRICA E LUZES DO TETO
# =============================================================================
c_luz = U.colecao("Iluminacao")
FLUOR = [(-1.5, 3.2), (-1.8, -1.6), (1.4, 2.4), (4.4, -0.6), (4.4, 2.2)]
for i, (x, y) in enumerate(FLUOR):
    O.luminaria_tubular((x, y, Z_TETO), 0 if i != 1 else PI / 2, M, c_luz)
canos = []
canos += O.eletroduto([(X0 + 0.03, 1.0, 0.3), (X0 + 0.03, 1.0, Z_TETO - 0.08),
                       (X0 + 0.03, 3.6, Z_TETO - 0.08)], M, c_luz)
canos += O.eletroduto([(1.18, Y1 - 0.03, 1.1), (1.18, Y1 - 0.03, Z_TETO - 0.08),
                       (3.6, Y1 - 0.03, Z_TETO - 0.08)], M, c_luz)
canos += O.eletroduto([(X1 - 0.03, -2.0, 0.3), (X1 - 0.03, -2.0, Z_TETO - 0.08),
                       (X1 - 0.03, 1.5, Z_TETO - 0.08)], M, c_luz)
canos += O.tomada((X0 + 0.02, 1.0, 0.3), PI / 2, M, c_luz)
canos += O.tomada((1.18, Y1 - 0.02, 1.1), 0, M, c_luz)
canos += O.tomada((X1 - 0.02, -2.0, 0.3), -PI / 2, M, c_luz)
grupo("Eletrica", canos)

# =============================================================================
# 8. MARCAS PARA O JOGO
# =============================================================================
c_marcas = U.colecao("Marcas")
U.marca("MARCA_LuzMesa", (0, 0, 1.62), c_marcas)
for i, (x, y) in enumerate(FLUOR):
    U.marca(f"MARCA_Fluor_{i}", (x, y, Z_TETO - 0.1), c_marcas)
U.marca("MARCA_Camera", (-2.4, -2.2, 1.75), c_marcas)
U.marca("MARCA_Rua", (PORTA_X, Y0 - 1.0, 2.5), c_marcas)

# =============================================================================
# 9. SALVAR E EXPORTAR
# =============================================================================
os.makedirs(os.path.dirname(SAIDA_GLB), exist_ok=True)
os.makedirs(PASTA_RENDER, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=SAIDA_BLEND)
bpy.ops.export_scene.gltf(
    filepath=SAIDA_GLB,
    export_format="GLB",
    export_apply=True,
    export_lights=False,
    export_cameras=False,
    export_image_format="AUTO",
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
)
n_obj = sum(1 for o in bpy.data.objects if o.type == "MESH")
n_tri = sum(sum(len(p.vertices) - 2 for p in o.data.polygons)
            for o in bpy.data.objects if o.type == "MESH")
print(f"EXPORTADO: {n_obj} objetos, {n_tri} triângulos, {os.path.getsize(SAIDA_GLB) / 1e6:.1f} MB")

# =============================================================================
# 10. RENDER DE PRÉVIA (luzes e câmeras só do render)
# =============================================================================
if os.environ.get("RENDER", "1") != "0":
    c_render = U.colecao("SoRender")

    def luz(nome, tipo, pos, energia, cor, tam=None, rot=(0, 0, 0)):
        dados = bpy.data.lights.new(nome, tipo)
        dados.energy = energia
        dados.color = cor
        if tam and tipo == "AREA":
            dados.shape = "RECTANGLE"
            dados.size, dados.size_y = tam
        obj = bpy.data.objects.new(nome, dados)
        obj.location = pos
        obj.rotation_euler = rot
        c_render.objects.link(obj)

    luz("Luz_Mesa", "AREA", (0, 0, 1.6), 260, (1.0, 0.86, 0.66), (1.5, 0.35))
    for i, (x, y) in enumerate(FLUOR):
        rz = 0 if i != 1 else PI / 2
        luz(f"Luz_Fluor_{i}", "AREA", (x, y, Z_TETO - 0.08), 150, (0.9, 0.95, 1.0), (1.2, 0.15),
            (0, 0, rz))
    luz("Luz_Rua", "POINT", (PORTA_X + 1.5, Y0 - 1.5, 3.2), 300, (1.0, 0.7, 0.35))

    mundo = bpy.data.worlds.new("Mundo")
    mundo.use_nodes = True
    mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.012, 0.02, 1)
    cena.world = mundo

    cena.render.engine = "BLENDER_EEVEE"
    ee = cena.eevee
    for attr, val in (("use_raytracing", True), ("taa_render_samples", 64),
                      ("use_shadows", True), ("fast_gi_method", "GLOBAL_ILLUMINATION")):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except Exception:
                pass
    cena.render.resolution_x, cena.render.resolution_y = 1600, 900
    cena.view_settings.view_transform = "AgX"
    cena.view_settings.look = "AgX - Medium High Contrast"

    vistas = {
        "geral": ((-2.9, -2.6, 1.75), (0.6, 1.8, 0.9), 22),
        "mira": ((-1.95, -0.35, 1.08), (0.9, 0.25, 0.78), 30),
        "balcao": ((1.6, -0.8, 1.6), (-1.6, 3.4, 1.2), 24),
        "salao": ((-0.6, 2.0, 1.7), (4.5, -0.8, 0.9), 22),
    }
    for nome, (loc, alvo, lente) in vistas.items():
        cd = bpy.data.cameras.new(f"Cam_{nome}")
        cd.lens = lente
        cam = bpy.data.objects.new(f"Cam_{nome}", cd)
        cam.location = loc
        c_render.objects.link(cam)
        t = bpy.data.objects.new(f"Alvo_{nome}", None)
        t.location = alvo
        c_render.objects.link(t)
        cam.constraints.new("TRACK_TO").target = t
        cena.camera = cam
        cena.render.filepath = os.path.join(PASTA_RENDER, f"boteco_{nome}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDER:", cena.render.filepath)

    bpy.ops.wm.save_as_mainfile(filepath=SAIDA_BLEND)
print("FIM OK")
