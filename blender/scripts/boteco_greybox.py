"""
Greybox do boteco — Etapa 0.

Constrói o bar em blocos simples, em escala real (metros), para acertar
proporção e enquadramento. Gera:
  - blender/boteco_greybox.blend          (arquivo para abrir no Blender)
  - game/public/models/boteco_greybox.glb (cena que o jogo carrega)
  - blender/renders/greybox.png           (prévia renderizada)

Rodar (da raiz do projeto):
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python blender/scripts/boteco_greybox.py

Convenções:
  - Eixo Z para cima, origem no centro do pano da mesa, no chão.
  - Objetos com prefixo "MARCA_" são marcadores (empties) que o jogo lê
    para posicionar luzes e câmera; não têm geometria.
"""

import math
import os

import bpy

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SAIDA_BLEND = os.path.join(RAIZ, "blender", "boteco_greybox.blend")
SAIDA_GLB = os.path.join(RAIZ, "game", "public", "models", "boteco_greybox.glb")
SAIDA_RENDER = os.path.join(RAIZ, "blender", "renders", "greybox.png")

# --- Medidas (metros) -------------------------------------------------------
SALA_X, SALA_Y, SALA_Z = 9.0, 7.0, 3.2  # comprimento, largura, pé-direito
PAREDE = 0.15

# Mesa de bar: área de jogo 2,20 × 1,10 (proporção 2:1)
PANO_X, PANO_Y = 2.20, 1.10
TABELA_LARG = 0.16  # largura da borda de madeira (inclui a borracha)
ALTURA_PANO = 0.80
MESA_X = PANO_X + 2 * TABELA_LARG
MESA_Y = PANO_Y + 2 * TABELA_LARG

# Paleta do boteco (sRGB 0–1)
PALETA = {
    "piso": (0.55, 0.42, 0.33),        # ladrilho hidráulico (terracota gasto)
    "azulejo": (0.86, 0.88, 0.84),     # azulejo branco meia-parede
    "faixa": (0.10, 0.36, 0.22),       # faixa verde-garrafa
    "parede": (0.85, 0.74, 0.45),      # amarelo-mostarda descascado
    "teto": (0.80, 0.78, 0.72),
    "madeira": (0.28, 0.15, 0.08),     # madeira escura envernizada
    "pano": (0.05, 0.38, 0.18),        # pano verde
    "formica": (0.70, 0.20, 0.15),     # fórmica vermelha do balcão
    "granito": (0.22, 0.20, 0.20),
    "metal": (0.55, 0.56, 0.58),
    "aco_porta": (0.45, 0.47, 0.48),
    "plastico_verm": (0.80, 0.10, 0.08),
    "plastico_amar": (0.95, 0.75, 0.10),
    "vidro_verde": (0.10, 0.45, 0.25),
    "tv": (0.08, 0.08, 0.08),
    "geladeira": (0.92, 0.92, 0.92),
}


def srgb_para_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def material(nome, cor, rugosidade=0.7, metalico=0.0, emissao=0.0):
    mat = bpy.data.materials.get(nome)
    if mat:
        return mat
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    lin = tuple(srgb_para_linear(c) for c in cor) + (1.0,)
    bsdf.inputs["Base Color"].default_value = lin
    bsdf.inputs["Roughness"].default_value = rugosidade
    bsdf.inputs["Metallic"].default_value = metalico
    if emissao > 0:
        bsdf.inputs["Emission Color"].default_value = lin
        bsdf.inputs["Emission Strength"].default_value = emissao
    mat.diffuse_color = lin
    return mat


def colecao(nome):
    col = bpy.data.collections.new(nome)
    bpy.context.scene.collection.children.link(col)
    return col


def caixa(nome, tam, pos, mat, col, rot_z=0.0):
    """Cria uma caixa com tamanho total `tam` (x, y, z) centrada em `pos`."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=pos)
    obj = bpy.context.active_object
    obj.name = nome
    obj.scale = tam
    obj.rotation_euler[2] = rot_z
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.data.materials.append(mat)
    mover_para(obj, col)
    return obj


def cilindro(nome, raio, altura, pos, mat, col, vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=raio, depth=altura, location=pos, vertices=vertices
    )
    obj = bpy.context.active_object
    obj.name = nome
    obj.data.materials.append(mat)
    mover_para(obj, col)
    return obj


def mover_para(obj, col):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    col.objects.link(obj)


def marca(nome, pos, col):
    vazio = bpy.data.objects.new(nome, None)
    vazio.location = pos
    vazio.empty_display_size = 0.2
    col.objects.link(vazio)
    return vazio


# --- Cena limpa -------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
cena = bpy.context.scene
cena.unit_settings.system = "METRIC"

M = {k: material(k, v) for k, v in PALETA.items()}
M["pano"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
M["madeira"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.35
M["metal"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
M["metal"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.4
luz_tv = material("tela_tv", (0.35, 0.65, 0.95), emissao=1.5)

# A sala fica deslocada: a mesa no centro-esquerda, o balcão no fundo.
# Origem (0,0) = centro da mesa.
SALA_CX, SALA_CY = 1.2, 0.6  # centro da sala em relação à mesa
x0, x1 = SALA_CX - SALA_X / 2, SALA_CX + SALA_X / 2
y0, y1 = SALA_CY - SALA_Y / 2, SALA_CY + SALA_Y / 2

# --- Estrutura --------------------------------------------------------------
c_est = colecao("Estrutura")
caixa("Piso", (SALA_X, SALA_Y, 0.02), (SALA_CX, SALA_CY, -0.01), M["piso"], c_est)
caixa("Teto", (SALA_X, SALA_Y, 0.05), (SALA_CX, SALA_CY, SALA_Z + 0.025), M["teto"], c_est)

ALT_AZULEJO = 1.5
ALT_FAIXA = 0.08


def parede(nome, comprimento, centro, eixo, lado):
    """Parede com azulejo embaixo, faixa verde e pintura em cima.
    eixo='x' → parede ao longo de X; lado = +1/-1 para onde é o 'dentro'."""
    cx, cy = centro
    partes = [
        ("Azulejo", ALT_AZULEJO, ALT_AZULEJO / 2, M["azulejo"]),
        ("Faixa", ALT_FAIXA, ALT_AZULEJO + ALT_FAIXA / 2, M["faixa"]),
        ("Pintura", SALA_Z - ALT_AZULEJO - ALT_FAIXA,
         ALT_AZULEJO + ALT_FAIXA + (SALA_Z - ALT_AZULEJO - ALT_FAIXA) / 2, M["parede"]),
    ]
    for sufixo, h, z, mat in partes:
        if eixo == "x":
            caixa(f"{nome}_{sufixo}", (comprimento, PAREDE, h), (cx, cy, z), mat, c_est)
        else:
            caixa(f"{nome}_{sufixo}", (PAREDE, comprimento, h), (cx, cy, z), mat, c_est)


parede("Parede_Fundo", SALA_X, (SALA_CX, y1 + PAREDE / 2), "x", -1)
parede("Parede_Esq", SALA_Y, (x0 - PAREDE / 2, SALA_CY), "y", 1)
parede("Parede_Dir", SALA_Y, (x1 + PAREDE / 2, SALA_CY), "y", -1)

# Parede da frente com vão da porta de aço (3 m de largura)
PORTA_L, PORTA_H = 3.0, 2.6
porta_cx = SALA_CX + 1.5
esq_len = (porta_cx - PORTA_L / 2) - x0
dir_len = x1 - (porta_cx + PORTA_L / 2)
parede("Parede_Frente_A", esq_len, (x0 + esq_len / 2, y0 - PAREDE / 2), "x", 1)
parede("Parede_Frente_B", dir_len, (x1 - dir_len / 2, y0 - PAREDE / 2), "x", 1)
caixa("Parede_Frente_Verga", (PORTA_L, PAREDE, SALA_Z - PORTA_H),
      (porta_cx, y0 - PAREDE / 2, PORTA_H + (SALA_Z - PORTA_H) / 2), M["parede"], c_est)
# Porta de aço meio aberta (enrolada até 1,6 m)
caixa("Porta_Aco", (PORTA_L, 0.05, PORTA_H - 1.6),
      (porta_cx, y0 - PAREDE / 2, 1.6 + (PORTA_H - 1.6) / 2), M["aco_porta"], c_est)
caixa("Porta_Rolo", (PORTA_L + 0.1, 0.3, 0.3),
      (porta_cx, y0 - 0.05, PORTA_H + 0.15), M["aco_porta"], c_est)

# --- Mesa de sinuca ---------------------------------------------------------
c_mesa = colecao("Mesa")
ESP_PANO = 0.05
caixa("Mesa_Pano", (PANO_X, PANO_Y, ESP_PANO), (0, 0, ALTURA_PANO - ESP_PANO / 2),
      M["pano"], c_mesa)
ALT_TABELA = 0.06  # altura da tabela acima do pano
for nome, tam, pos in [
    ("Mesa_Tabela_N", (MESA_X, TABELA_LARG, ALT_TABELA + 0.12), (0, PANO_Y / 2 + TABELA_LARG / 2)),
    ("Mesa_Tabela_S", (MESA_X, TABELA_LARG, ALT_TABELA + 0.12), (0, -PANO_Y / 2 - TABELA_LARG / 2)),
    ("Mesa_Tabela_L", (TABELA_LARG, PANO_Y, ALT_TABELA + 0.12), (PANO_X / 2 + TABELA_LARG / 2, 0)),
    ("Mesa_Tabela_O", (TABELA_LARG, PANO_Y, ALT_TABELA + 0.12), (-PANO_X / 2 - TABELA_LARG / 2, 0)),
]:
    caixa(nome, tam, (pos[0], pos[1], ALTURA_PANO + ALT_TABELA - (ALT_TABELA + 0.12) / 2),
          M["madeira"], c_mesa)
caixa("Mesa_Saia", (MESA_X - 0.04, MESA_Y - 0.04, 0.25), (0, 0, ALTURA_PANO - 0.18),
      M["madeira"], c_mesa)
for i, (sx, sy) in enumerate([(1, 1), (1, -1), (-1, 1), (-1, -1)]):
    caixa(f"Mesa_Pe_{i}", (0.14, 0.14, ALTURA_PANO - 0.3),
          (sx * (MESA_X / 2 - 0.15), sy * (MESA_Y / 2 - 0.15), (ALTURA_PANO - 0.3) / 2),
          M["madeira"], c_mesa)
# Caçapas (marcadores visuais: cilindros pretos)
caçapa_mat = material("cacapa", (0.02, 0.02, 0.02))
for i, (px, py) in enumerate([
    (-PANO_X / 2, -PANO_Y / 2), (0, -PANO_Y / 2 - 0.02), (PANO_X / 2, -PANO_Y / 2),
    (-PANO_X / 2, PANO_Y / 2), (0, PANO_Y / 2 + 0.02), (PANO_X / 2, PANO_Y / 2),
]):
    cilindro(f"Mesa_Cacapa_{i}", 0.055, 0.02, (px, py, ALTURA_PANO + 0.001), caçapa_mat, c_mesa)
# Cofre de ficha (característico de mesa de bar)
caixa("Mesa_Cofre_Ficha", (0.22, 0.06, 0.12), (0, -MESA_Y / 2 - 0.02, ALTURA_PANO - 0.15),
      M["metal"], c_mesa)

# Luminária pendente sobre a mesa
cilindro("Luminaria_Haste", 0.01, SALA_Z - 1.75, (0, 0, 1.75 + (SALA_Z - 1.75) / 2),
         M["metal"], c_mesa, 8)
caixa("Luminaria_Cupula", (1.3, 0.35, 0.18), (0, 0, 1.68), M["vidro_verde"], c_mesa)

# --- Balcão e fundo ---------------------------------------------------------
c_bar = colecao("Balcao")
BALC_Y = y1 - 1.6
caixa("Balcao_Corpo", (4.2, 0.55, 1.05), (SALA_CX + 1.8, BALC_Y, 0.525), M["formica"], c_bar)
caixa("Balcao_Tampo", (4.3, 0.65, 0.04), (SALA_CX + 1.8, BALC_Y, 1.07), M["granito"], c_bar)
caixa("Balcao_Estufa", (0.9, 0.45, 0.4), (SALA_CX + 0.6, BALC_Y, 1.29), M["metal"], c_bar)
for i in range(3):
    caixa(f"Prateleira_{i}", (3.4, 0.25, 0.03),
          (SALA_CX + 1.8, y1 - 0.13, 1.4 + i * 0.4), M["madeira"], c_bar)
caixa("Geladeira", (0.75, 0.7, 2.0), (x1 - 0.5, y1 - 0.4, 1.0), M["geladeira"], c_bar)

# --- Mesas de plástico ------------------------------------------------------
c_salao = colecao("Salao")
for i, (mx, my, cor) in enumerate([
    (3.4, -1.8, "plastico_amar"), (5.0, -1.4, "plastico_verm"), (4.4, 0.2, "plastico_amar"),
]):
    caixa(f"MesaPlastico_{i}_Tampo", (0.7, 0.7, 0.04), (mx, my, 0.72), M[cor], c_salao)
    caixa(f"MesaPlastico_{i}_Base", (0.55, 0.55, 0.7), (mx, my, 0.35), M[cor], c_salao)
    for j, (dx, dy) in enumerate([(0.55, 0), (-0.55, 0)]):
        caixa(f"Cadeira_{i}_{j}_Assento", (0.42, 0.42, 0.04), (mx + dx, my + dy, 0.44),
              M[cor], c_salao)
        caixa(f"Cadeira_{i}_{j}_Encosto",
              (0.04, 0.42, 0.45), (mx + dx + math.copysign(0.2, dx), my + dy, 0.68),
              M[cor], c_salao)

# TV de tubo no alto da parede direita
caixa("TV_Caixa", (0.45, 0.55, 0.45), (x1 - 0.3, -1.0, 2.5), M["tv"], c_salao)
caixa("TV_Tela", (0.01, 0.42, 0.32), (x1 - 0.53, -1.0, 2.5), luz_tv, c_salao)
# Suporte de tacos na parede esquerda
caixa("Suporte_Tacos", (0.05, 0.9, 1.3), (x0 + 0.03, 0.0, 1.25), M["madeira"], c_salao)
# Lousa de placar
caixa("Lousa", (0.03, 0.8, 0.6), (x0 + 0.02, -1.4, 1.6), material("lousa", (0.07, 0.12, 0.09)),
      c_salao)

# --- Marcadores para o jogo -------------------------------------------------
c_marcas = colecao("Marcas")
marca("MARCA_LuzMesa", (0, 0, 1.6), c_marcas)
marca("MARCA_LuzSalao", (3.6, -0.8, SALA_Z - 0.1), c_marcas)
marca("MARCA_LuzBalcao", (SALA_CX + 1.8, BALC_Y + 0.3, SALA_Z - 0.1), c_marcas)
marca("MARCA_Camera", (-2.6, -2.4, 1.9), c_marcas)

# --- Salvar e exportar ------------------------------------------------------
os.makedirs(os.path.dirname(SAIDA_GLB), exist_ok=True)
os.makedirs(os.path.dirname(SAIDA_RENDER), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=SAIDA_BLEND)
bpy.ops.export_scene.gltf(
    filepath=SAIDA_GLB,
    export_format="GLB",
    export_apply=True,
    export_lights=False,
    export_cameras=False,
)

# --- Render de prévia (só para avaliação; não vai para o jogo) --------------
c_render = colecao("SoRender")


def luz(nome, tipo, pos, energia, cor=(1.0, 0.85, 0.65), tamanho=None):
    dados = bpy.data.lights.new(nome, tipo)
    dados.energy = energia
    dados.color = cor
    if tamanho and tipo == "AREA":
        dados.shape = "RECTANGLE"
        dados.size, dados.size_y = tamanho
    obj = bpy.data.objects.new(nome, dados)
    obj.location = pos
    c_render.objects.link(obj)
    return obj


luz("Luz_Mesa", "AREA", (0, 0, 1.58), 350, (1.0, 0.9, 0.72), (1.2, 0.3))
luz("Luz_Salao", "POINT", (3.6, -0.8, SALA_Z - 0.2), 400, (0.85, 0.95, 1.0))
luz("Luz_Balcao", "POINT", (SALA_CX + 1.8, BALC_Y + 0.3, SALA_Z - 0.2), 300)

mundo = bpy.data.worlds.new("Mundo")
mundo.use_nodes = True
mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.01, 0.015, 1)
cena.world = mundo

cam_dados = bpy.data.cameras.new("Camera")
cam_dados.lens = 24
cam = bpy.data.objects.new("Camera", cam_dados)
cam.location = (-3.2, -2.9, 2.2)
c_render.objects.link(cam)
alvo = bpy.data.objects.new("Alvo", None)
alvo.location = (1.0, 0.6, 0.9)
c_render.objects.link(alvo)
rastrear = cam.constraints.new("TRACK_TO")
rastrear.target = alvo
cena.camera = cam

for motor in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        cena.render.engine = motor
        break
    except TypeError:
        continue
cena.render.resolution_x = 1280
cena.render.resolution_y = 720
cena.render.filepath = SAIDA_RENDER
cena.view_settings.view_transform = "AgX"
bpy.ops.render.render(write_still=True)

# Salva de novo com luzes e câmera de prévia (o .glb já foi exportado sem elas)
bpy.ops.wm.save_as_mainfile(filepath=SAIDA_BLEND)
print("OK:", SAIDA_BLEND, SAIDA_GLB, SAIDA_RENDER)
