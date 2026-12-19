"""Kit de objetos do boteco. Cada função devolve uma lista de objetos
(o chamador junta tudo por grupo, para o jogo ficar leve)."""

import math

import bmesh
import bpy

import util as U
from util import rng

PI = math.pi


# --- Garrafas ---------------------------------------------------------------
# perfis (raio, z) de baixo para cima; "rotulo" = índices das faixas com rótulo
PERFIS = {
    "cachaca": ([(0.0, 0), (0.036, 0), (0.038, 0.01), (0.038, 0.18), (0.034, 0.205),
                 (0.014, 0.235), (0.012, 0.28), (0.013, 0.285), (0.013, 0.30), (0.0, 0.30)],
                (2,)),
    "conhaque": ([(0.0, 0), (0.042, 0), (0.044, 0.01), (0.044, 0.15), (0.03, 0.19),
                  (0.014, 0.205), (0.013, 0.25), (0.014, 0.255), (0.014, 0.27), (0.0, 0.27)],
                 (2,)),
    "vinho": ([(0.0, 0), (0.037, 0), (0.038, 0.01), (0.038, 0.20), (0.03, 0.24),
               (0.013, 0.27), (0.012, 0.31), (0.013, 0.315), (0.013, 0.33), (0.0, 0.33)], (2,)),
    "licor": ([(0.0, 0), (0.03, 0), (0.045, 0.02), (0.045, 0.12), (0.028, 0.16),
               (0.012, 0.18), (0.011, 0.21), (0.012, 0.215), (0.012, 0.225), (0.0, 0.225)], (3,)),
    "seiscentos": ([(0.0, 0), (0.036, 0), (0.038, 0.01), (0.038, 0.17), (0.03, 0.2),
                    (0.014, 0.25), (0.013, 0.285), (0.015, 0.29), (0.015, 0.295), (0.0, 0.295)],
                   (2,)),
}
VIDROS = {"cachaca": "vidro_transp", "conhaque": "vidro_ambar", "vinho": "vidro_verde",
          "licor": "vidro_transp", "seiscentos": "vidro_ambar"}


def garrafa(tipo, pos, M, col, rot_z=0.0, celula=None):
    perfil, faixas_rotulo = PERFIS[tipo]
    n = len(perfil) - 1
    vidro = M[VIDROS[tipo]]
    tampa = M["metal_preto"] if tipo != "seiscentos" else M["lata_amar"]
    mats = [vidro, M["rotulos"], tampa]
    idx = []
    for k in range(n):
        if k in faixas_rotulo:
            idx.append(1)
        elif k >= n - 2:
            idx.append(2)
        else:
            idx.append(0)
    obj = U.torneado(f"Garrafa_{tipo}", perfil, pos, mats, col, seg=14, mats=idx)
    obj.rotation_euler[2] = rot_z
    # UV do rótulo numa célula do atlas 4×4
    ci, cj = celula if celula else (rng.randrange(4), rng.randrange(4))
    me = obj.data
    me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    z0, z1 = perfil[faixas_rotulo[0]][1], perfil[faixas_rotulo[-1] + 1][1]
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if p.material_index == 1:
                u = (math.atan2(co.y, co.x) / (2 * PI)) % 1.0
                v = (co.z - z0) / max(1e-4, z1 - z0)
                uv[li].uv = ((ci + 0.02 + u * 0.96) / 4, (cj + 0.02 + v * 0.96) / 4)
            else:
                uv[li].uv = (0.0, 0.0)
    return obj


def fileira_garrafas(x0, x1, y, z, M, col, prof=0.0):
    objs = []
    x = x0
    tipos = list(PERFIS)
    while x < x1:
        t = rng.choice(tipos)
        r = PERFIS[t][0][3][0]
        x += r
        if x + r > x1:
            break
        dy = rng.uniform(-0.03, 0.03) + prof
        objs.append(garrafa(t, (x, y + dy, z), M, col, rot_z=rng.uniform(0, 2 * PI)))
        x += r + rng.uniform(0.004, 0.02)
    return objs


# --- Engradado de cerveja ---------------------------------------------------
def engradado(pos, cor, M, col, rot_z=0.0, cheio=True):
    cx, cy, cz = pos
    L, P, A, e = 0.50, 0.34, 0.28, 0.012
    m = M[cor]
    objs = [
        U.caixa("Eng_Fundo", (L, P, e), (0, 0, e / 2), m, col),
        U.caixa("Eng_F", (L, e, A), (0, -P / 2 + e / 2, A / 2), m, col, chanfro=0.003),
        U.caixa("Eng_T", (L, e, A), (0, P / 2 - e / 2, A / 2), m, col, chanfro=0.003),
        U.caixa("Eng_E", (e, P, A), (-L / 2 + e / 2, 0, A / 2), m, col, chanfro=0.003),
        U.caixa("Eng_D", (e, P, A), (L / 2 - e / 2, 0, A / 2), m, col, chanfro=0.003),
        # borda reforçada e alças
        U.caixa("Eng_Borda", (L + 0.012, P + 0.012, 0.025), (0, 0, A - 0.012), m, col,
                chanfro=0.004),
    ]
    # furo da alça (simulado com faixa escura)
    for s in (-1, 1):
        objs.append(U.caixa("Eng_Alca", (0.004, 0.12, 0.035), (s * (L / 2 + 0.0005), 0, A - 0.05),
                            M["borracha_preta"], col))
    # divisórias 6 × 4
    for i in range(1, 6):
        objs.append(U.caixa("Eng_DivX", (0.006, P - 2 * e, A * 0.7),
                            (-L / 2 + i * L / 6, 0, A * 0.35), m, col))
    for j in range(1, 4):
        objs.append(U.caixa("Eng_DivY", (L - 2 * e, 0.006, A * 0.7),
                            (0, -P / 2 + j * P / 4, A * 0.35), m, col))
    if cheio:
        for i in range(6):
            for j in range(4):
                if rng.random() < 0.15:
                    continue
                gx = -L / 2 + (i + 0.5) * L / 6
                gy = -P / 2 + (j + 0.5) * P / 4
                objs.append(garrafa("seiscentos", (gx, gy, e), M, col))
    g = U.juntar(objs, "Engradado")
    g.rotation_euler[2] = rot_z
    g.location = (cx, cy, cz)
    return [g]


# --- Mobília de plástico ----------------------------------------------------
def cadeira_plastica(pos, rot_z, cor, M, col):
    m = M[cor]
    objs = [U.caixa("Cad_Assento", (0.44, 0.42, 0.03), (0, 0, 0.45), m, col, chanfro=0.012)]
    encosto = U.caixa("Cad_Encosto", (0.44, 0.025, 0.36), (0, 0.21, 0.66), m, col,
                      rot=(-0.18, 0, 0), chanfro=0.01)
    objs.append(encosto)
    for k in range(3):
        objs.append(U.caixa("Cad_Fenda", (0.30, 0.03, 0.018),
                            (0, 0.215 + 0.004, 0.58 + k * 0.07), M["borracha_preta"], col,
                            rot=(-0.18, 0, 0)))
    for sx in (-1, 1):
        objs.append(U.caixa("Cad_Braco", (0.035, 0.40, 0.03), (sx * 0.215, 0.0, 0.62), m, col,
                            chanfro=0.01))
        objs.append(U.caixa("Cad_BracoP", (0.03, 0.03, 0.17), (sx * 0.215, -0.17, 0.54), m, col))
        for sy in (-1, 1):
            objs.append(U.cilindro("Cad_Perna", 0.018, 0.46, (sx * 0.19, sy * 0.17, 0.225), m, col,
                                   vert=10, rot=(sy * 0.12, -sx * 0.12, 0), raio2=0.014))
    g = U.juntar(objs, "Cadeira")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def mesa_plastica(pos, rot_z, cor, M, col):
    m = M[cor]
    objs = [U.caixa("MP_Tampo", (0.70, 0.70, 0.035), (0, 0, 0.71), m, col, chanfro=0.012),
            U.caixa("MP_Saia", (0.64, 0.64, 0.05), (0, 0, 0.67), m, col)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(U.caixa("MP_Perna", (0.05, 0.05, 0.70), (sx * 0.29, sy * 0.29, 0.35), m,
                                col, rot=(sy * 0.06, -sx * 0.06, 0), chanfro=0.008))
    g = U.juntar(objs, "MesaPlastica")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def banqueta(pos, M, col):
    perfil = [(0.0, 0.70), (0.16, 0.70), (0.175, 0.715), (0.175, 0.735), (0.16, 0.75),
              (0.0, 0.75)]
    objs = [U.torneado("Banq_Assento", perfil, (0, 0, 0), M["mogno_tabela"], col, seg=28)]
    for k in range(4):
        a = PI / 4 + k * PI / 2
        objs.append(U.cilindro("Banq_Perna", 0.017, 0.72, (0.13 * math.cos(a), 0.13 * math.sin(a),
                               0.35), M["mogno_tabela"], col, vert=10,
                               rot=(-math.sin(a) * 0.12, math.cos(a) * 0.12, 0)))
        b = a + PI / 2
        objs.append(U.cilindro("Banq_Apoio", 0.012, 0.2, (0.106 * math.cos(a + PI / 4),
                               0.106 * math.sin(a + PI / 4), 0.25), M["mogno_tabela"], col,
                               vert=8, rot=(PI / 2, 0, b - PI / 4 + PI / 2)))
    g = U.juntar(objs, "Banqueta")
    g.location = pos
    return [g]


# --- Balcão e área de trás --------------------------------------------------
def balcao(x0, x1, y, M, col):
    """Balcão com frente de laminado, filete branco e tampo de granito. y = linha da frente."""
    comp = x1 - x0
    cx = (x0 + x1) / 2
    objs = [
        U.caixa("Balcao_Corpo", (comp, 0.62, 1.02), (cx, y + 0.31, 0.51), M["balcao_frente"], col),
        U.caixa("Balcao_Filete", (comp + 0.01, 0.015, 0.05), (cx, y - 0.004, 0.97),
                M["placa_branca"], col),
        U.caixa("Balcao_Rodape", (comp, 0.02, 0.10), (cx, y + 0.02, 0.05), M["metal_preto"], col),
        U.caixa("Balcao_Tampo", (comp + 0.06, 0.72, 0.04), (cx, y + 0.31, 1.04), M["granito"], col,
                chanfro=0.006),
    ]
    g = U.juntar(objs, "Balcao")
    U.uv_mundo(g, 1.0)
    return [g]


def estufa(pos, M, col):
    x, y, z = pos
    L, P, A = 0.80, 0.42, 0.38
    objs = [U.caixa("Est_Base", (L, P, 0.05), (0, 0, 0.025), M["inox"], col, chanfro=0.006),
            U.caixa("Est_Teto", (L, P, 0.04), (0, 0, A), M["inox"], col, chanfro=0.006)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(U.caixa("Est_Coluna", (0.02, 0.02, A), (sx * (L / 2 - 0.01),
                                sy * (P / 2 - 0.01), A / 2), M["inox"], col))
    objs.append(U.caixa("Est_Vidro", (L - 0.02, P - 0.02, A - 0.06), (0, 0, A / 2),
                        M["vidro"], col))
    objs.append(U.caixa("Est_Bandeja", (L - 0.06, P - 0.06, 0.01), (0, 0, 0.18), M["inox"], col))
    # salgados: coxinhas (gota) e pastéis
    for k in range(7):
        objs.append(U.esfera("Coxinha", 0.032, (-0.32 + k * 0.05, -0.09 + (k % 2) * 0.03, 0.085),
                             M["coxinha"], col, 12, 8, escala=(1, 1, 1.3)))
        objs.append(U.cilindro("CoxBico", 0.022, 0.04, (-0.32 + k * 0.05,
                               -0.09 + (k % 2) * 0.03, 0.135), M["coxinha"], col, vert=10,
                               raio2=0.002))
    for k in range(5):
        objs.append(U.caixa("Pastel", (0.12, 0.07, 0.025), (0.05 + (k % 3) * 0.1,
                            -0.06 + (k // 3) * 0.09, 0.2), M["pastel"], col, chanfro=0.01,
                            rot=(0, 0, rng.uniform(-0.3, 0.3))))
    objs.append(U.cilindro("Est_Lampada", 0.012, L - 0.1, (0, 0, A - 0.04), M["lampada"], col,
                           vert=8, rot=(0, PI / 2, 0)))
    g = U.juntar(objs, "Estufa")
    g.location = (x, y, z)
    return [g]


def pote(pos, conteudo, M, col):
    """Pote de vidro com tampa (ovo colorido, amendoim, bala)."""
    x, y, z = pos
    objs = [U.cilindro("Pote", 0.07, 0.22, (0, 0, 0.11), M["vidro"], col, vert=20),
            U.cilindro("Pote_Tampa", 0.072, 0.03, (0, 0, 0.235), M["plastico_vermelho"], col,
                       vert=20)]
    if conteudo == "ovo":
        for k in range(9):
            objs.append(U.esfera("Ovo", 0.022, (rng.uniform(-0.035, 0.035),
                                 rng.uniform(-0.035, 0.035), 0.03 + (k // 3) * 0.045),
                                 M["ovo_rosa"], col, 10, 6, escala=(1, 1, 1.3)))
    else:
        objs.append(U.cilindro("Conteudo", 0.064, 0.15, (0, 0, 0.08),
                               M["amendoim" if conteudo == "amendoim" else "plastico_amarelo"],
                               col, vert=16))
    g = U.juntar(objs, "Pote")
    g.location = (x, y, z)
    return [g]


def aquecedor(pos, M, col):
    perfil = [(0.0, 0.0), (0.13, 0.0), (0.14, 0.02), (0.14, 0.42), (0.12, 0.46), (0.05, 0.47),
              (0.05, 0.5), (0.0, 0.5)]
    objs = [U.torneado("Aquecedor", perfil, (0, 0, 0), M["inox"], col, seg=28)]
    objs.append(U.caixa("Torneira", (0.06, 0.03, 0.03), (0, -0.16, 0.1), M["metal_preto"], col))
    g = U.juntar(objs, "Aquecedor")
    g.location = pos
    return [g]


def prateleira(x0, x1, y_parede, z, prof, M, col):
    comp = x1 - x0
    objs = [U.caixa("Prat", (comp, prof, 0.025), ((x0 + x1) / 2, y_parede - prof / 2, z),
                    M["prateleira"], col, chanfro=0.003)]
    for x in (x0 + 0.05, (x0 + x1) / 2, x1 - 0.05):
        objs.append(U.caixa("Mao_Francesa", (0.02, prof * 0.8, 0.12),
                            (x, y_parede - prof * 0.4, z - 0.07), M["metal_preto"], col))
    g = U.juntar(objs, "Prateleira")
    U.uv_mundo(g, 1.0)
    return [g]


def geladeira_expositora(pos, rot_z, M, col, letreiro="BEBIDA GELADA"):
    L, P, A = 0.68, 0.66, 1.95
    objs = [
        U.caixa("Gel_Corpo", (L, P, A), (0, 0, A / 2), M["geladeira"], col, chanfro=0.015),
        U.caixa("Gel_Vidro", (L - 0.10, 0.01, A - 0.45), (0, -P / 2 - 0.002, 0.88), M["vidro"],
                col),
        U.caixa("Gel_Interior", (L - 0.12, 0.005, A - 0.47), (0, P / 2 - 0.07, 0.88),
                M["luz_geladeira"], col),
        U.caixa("Gel_Letreiro", (L - 0.04, 0.01, 0.22), (0, -P / 2 - 0.005, A - 0.15),
                M["plastico_vermelho"], col),
        U.caixa("Gel_Puxador", (0.025, 0.03, 0.45), (L / 2 - 0.08, -P / 2 - 0.02, 1.0),
                M["aluminio"], col),
    ]
    objs.append(U.texto("Gel_Txt", letreiro, 0.055, (0, -P / 2 - 0.0115, A - 0.15),
                        M["placa_branca"], col, espessura=0.001))
    cores = ["lata_verm", "lata_azul", "lata_amar", "lata"]
    for k in range(5):
        zp = 0.25 + k * 0.30
        objs.append(U.caixa("Gel_Prat", (L - 0.12, P - 0.15, 0.01), (0, 0.02, zp), M["aluminio"],
                            col))
        cor = cores[k % len(cores)]
        for i in range(7):
            for j in range(2):
                if k == 4:
                    objs.append(garrafa("seiscentos", (-0.24 + i * 0.08, -0.15 + j * 0.1,
                                        zp + 0.005), M, col))
                else:
                    objs.append(U.cilindro("Lata", 0.033, 0.12, (-0.24 + i * 0.08,
                                           -0.15 + j * 0.1, zp + 0.065), M[cor], col, vert=14))
    g = U.juntar(objs, "Geladeira")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def gondola(pos, rot_z, M, col):
    """Prateleira branca de mercadinho com produtos (foto 1)."""
    L, P, A = 1.2, 0.38, 1.8
    objs = [U.caixa("Gon_Fundo", (L, 0.02, A), (0, P / 2, A / 2), M["plastico_branco"], col)]
    for s in (-1, 1):
        objs.append(U.caixa("Gon_Lado", (0.03, P, A), (s * L / 2, 0, A / 2), M["plastico_branco"],
                            col))
    cores = ["plastico_vermelho", "plastico_amarelo", "plastico_azul", "lata_verm",
             "plastico_branco", "tinta_azul", "coxinha"]
    for k in range(5):
        z = 0.1 + k * 0.36
        objs.append(U.caixa("Gon_Prat", (L, P, 0.02), (0, 0, z), M["plastico_branco"], col))
        x = -L / 2 + 0.05
        while x < L / 2 - 0.08:
            cor = M[rng.choice(cores)]
            if k % 2 == 0:
                w, h = rng.uniform(0.06, 0.12), rng.uniform(0.12, 0.24)
                objs.append(U.caixa("Produto", (w, 0.08, h), (x + w / 2, rng.uniform(-0.05, 0.05),
                                    z + h / 2 + 0.01), cor, col, chanfro=0.008))
            else:
                w, h = 0.06, rng.uniform(0.16, 0.26)
                objs.append(U.cilindro("Frasco", w / 2, h, (x + w / 2, rng.uniform(-0.05, 0.05),
                                       z + h / 2 + 0.01), cor, col, vert=12, chanfro=0.006))
            x += w + 0.012
    g = U.juntar(objs, "Gondola")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


# --- Área da sinuca ---------------------------------------------------------
def porta_tacos(pos, rot_z, M, col, taco_fn):
    L, P, A = 0.56, 0.14, 1.85
    objs = [U.caixa("PT_Fundo", (L - 0.04, 0.01, A - 0.08), (0, P / 2 - 0.01, A / 2),
                    M["cupula_verde"], col)]
    for s in (-1, 1):
        objs.append(U.caixa("PT_Lado", (0.04, P, A), (s * (L / 2 - 0.02), 0, A / 2),
                            M["mogno_tabela"], col, chanfro=0.006))
    objs.append(U.caixa("PT_Topo", (L, P + 0.02, 0.06), (0, 0, A - 0.03), M["mogno_tabela"], col,
                        chanfro=0.008))
    objs.append(U.caixa("PT_Base", (L, P + 0.02, 0.08), (0, 0, 0.04), M["mogno_tabela"], col,
                        chanfro=0.008))
    objs.append(U.caixa("PT_Suporte", (L - 0.06, P - 0.02, 0.025), (0, 0, 1.35),
                        M["mogno_tabela"], col))
    g = U.juntar(objs, "PortaTacos")
    tacos = []
    for k in range(7):
        if rng.random() < 0.2:
            continue
        x = -L / 2 + 0.07 + k * 0.07
        tacos.append(taco_fn("Taco_Parede", 1.45, (x, 0.0, 0.08), (0, rng.uniform(-0.03, 0.03), 0),
                             M, col))
    t = U.juntar(tacos, "PortaTacos_Tacos") if tacos else None
    out = [g] + ([t] if t else [])
    for o in out:
        o.rotation_euler[2] = rot_z
        o.location = pos
    return out


def relogio(pos, rot_z, M, col):
    objs = [U.cilindro("Rel_Aro", 0.17, 0.05, (0, 0, 0), M["metal_preto"], col, vert=40,
                       rot=(PI / 2, 0, 0)),
            U.cilindro("Rel_Face", 0.155, 0.052, (0, -0.001, 0), M["relogio_face"], col, vert=40,
                       rot=(PI / 2, 0, 0))]
    for k in range(12):
        a = k * PI / 6
        objs.append(U.caixa("Rel_Marca", (0.008, 0.004, 0.025 if k % 3 == 0 else 0.014),
                            (0.13 * math.sin(a), -0.028, 0.13 * math.cos(a)), M["tinta_preta"],
                            col, rot=(0, a, 0)))
    objs.append(U.caixa("Rel_Hora", (0.008, 0.004, 0.08), (0.03, -0.03, 0.02),
                        M["tinta_preta"], col, rot=(0, 1.1, 0)))
    objs.append(U.caixa("Rel_Min", (0.006, 0.004, 0.12), (-0.02, -0.031, 0.05),
                        M["tinta_preta"], col, rot=(0, -0.4, 0)))
    g = U.juntar(objs, "Relogio")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def quadro_branco(pos, rot_z, M, col):
    L, A = 1.2, 0.8
    objs = [U.caixa("QB_Moldura", (L, 0.025, A), (0, 0, 0), M["aluminio"], col, chanfro=0.005),
            U.caixa("QB_Face", (L - 0.04, 0.027, A - 0.04), (0, -0.001, 0), M["quadro_branco"],
                    col)]
    linhas = [("PLACAR DA SINUCA", 0.055, M["tinta_azul"], 0.3),
              ("ZÉ      |||| ||", 0.05, M["tinta_vermelha"], 0.15),
              ("TONHO   |||| |||| |", 0.05, M["tinta_azul"], 0.03),
              ("BIRA    |||", 0.05, M["tinta_vermelha"], -0.09),
              ("PRÓXIMA: VALE 2 CERVEJAS", 0.04, M["tinta_preta"], -0.27)]
    for txt, tam, mat, z in linhas:
        objs.append(U.texto("QB_Txt", txt, tam, (-L / 2 + 0.08, -0.016, z), mat, col,
                            espessura=0.0004, alinhar="LEFT"))
    objs.append(U.caixa("QB_Calha", (L * 0.9, 0.05, 0.02), (0, -0.03, -A / 2 - 0.01),
                        M["aluminio"], col))
    g = U.juntar(objs, "QuadroBranco")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def caixa_som(pos, rot_z, M, col):
    objs = [U.caixa("Som", (0.30, 0.25, 0.45), (0, 0, 0), M["metal_preto"], col, chanfro=0.012),
            U.cilindro("Som_Falante", 0.1, 0.01, (0, -0.126, -0.06), M["borracha_preta"], col,
                       vert=24, rot=(PI / 2, 0, 0)),
            U.cilindro("Som_Tweeter", 0.035, 0.01, (0, -0.126, 0.13), M["borracha_preta"], col,
                       vert=16, rot=(PI / 2, 0, 0)),
            U.caixa("Som_Suporte", (0.05, 0.25, 0.05), (0, 0.2, 0.15), M["metal_preto"], col)]
    g = U.juntar(objs, "CaixaSom")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def tv_tubo(pos, rot_z, M, col):
    objs = [U.caixa("TV_Corpo", (0.62, 0.48, 0.48), (0, 0.12, 0), M["metal_preto"], col,
                    chanfro=0.03),
            U.caixa("TV_Traseira", (0.42, 0.25, 0.34), (0, 0.42, 0), M["metal_preto"], col,
                    chanfro=0.03),
            U.caixa("TV_Tela", (0.50, 0.01, 0.37), (0, -0.125, 0.0), M["tela_tv"], col,
                    chanfro=0.004),
            U.caixa("TV_Suporte", (0.5, 0.55, 0.03), (0, 0.27, -0.255), M["metal_preto"], col),
            U.caixa("TV_MaoF", (0.03, 0.5, 0.25), (0, 0.27, -0.38), M["metal_preto"], col)]
    me = objs[2].data
    me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x / 0.5 + 0.5, co.z / 0.37 + 0.5)
    g = U.juntar(objs, "TV")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def placa(nome, linhas, pos, rot_z, tam, fundo, cor_txt, M, col, tam_txt=None):
    """Placa retangular com texto (fundo e texto são chaves de material)."""
    w, h = tam
    objs = [U.caixa(f"{nome}_Fundo", (w, 0.012, h), (0, 0, 0), M[fundo], col, chanfro=0.003)]
    n = len(linhas)
    tt = tam_txt or h / (n + 1.2)
    for k, l in enumerate(linhas):
        z = (n - 1) / 2 * tt * 1.15 - k * tt * 1.15
        t = U.texto(f"{nome}_T{k}", l, tt, (0, -0.0065, z), M[cor_txt], col, espessura=0.0006)
        xs = [v.co.x for v in t.data.vertices]
        largura = (max(xs) - min(xs)) if xs else 0
        if largura > 0.88 * w:  # encolhe o texto para caber na placa
            f = 0.88 * w / largura
            t.scale = (f, f, f)
        objs.append(t)
    g = U.juntar(objs, nome)
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def calendario(pos, rot_z, M, col):
    objs = [U.caixa("Cal_Papel", (0.32, 0.004, 0.46), (0, 0, 0), M["papel"], col),
            U.caixa("Cal_Topo", (0.32, 0.006, 0.12), (0, -0.001, 0.17), M["tinta_vermelha"], col),
            U.texto("Cal_Ano", "DEZEMBRO 2026", 0.03, (0, -0.0045, 0.17), M["placa_branca"], col,
                    espessura=0.0003)]
    for i in range(5):
        for j in range(7):
            objs.append(U.caixa("Cal_Dia", (0.025, 0.002, 0.018),
                                (-0.12 + j * 0.04, -0.003, 0.06 - i * 0.05), M["tinta_preta"],
                                col))
    g = U.juntar(objs, "Calendario")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def lixeira(pos, M, col):
    perfil = [(0.0, 0.0), (0.15, 0.0), (0.19, 0.55), (0.2, 0.56), (0.18, 0.56), (0.14, 0.02),
              (0.0, 0.02)]
    g = U.torneado("Lixeira", perfil, pos, M["lixeira"], col, seg=24)
    return [g]


# --- Teto, luz e instalação elétrica ----------------------------------------
def ventilador(pos, M, col):
    objs = [U.cilindro("Vent_Haste", 0.012, 0.35, (0, 0, -0.175), M["placa_branca"], col, vert=8),
            U.cilindro("Vent_Motor", 0.1, 0.1, (0, 0, -0.38), M["placa_branca"], col, vert=24,
                       chanfro=0.01)]
    for k in range(3):
        a = k * 2 * PI / 3
        objs.append(U.caixa("Vent_Pa", (0.55, 0.12, 0.008), (0.36 * math.cos(a), 0.36 * math.sin(a),
                            -0.4), M["mogno"], col, rot=(0.12, 0, a), chanfro=0.004))
    g = U.juntar(objs, "Ventilador")
    g.location = pos
    return [g]


def luminaria_tubular(pos, rot_z, M, col):
    objs = [U.caixa("Lum_Calha", (1.25, 0.16, 0.05), (0, 0, -0.025), M["placa_branca"], col,
                    chanfro=0.006)]
    for s in (-1, 1):
        objs.append(U.cilindro("Lum_Tubo", 0.013, 1.18, (0, s * 0.04, -0.065), M["fluorescente"],
                               col, vert=10, rot=(0, PI / 2, 0)))
    g = U.juntar(objs, "LuminariaTubular")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]


def luminaria_mesa(pos, M, col, altura_teto):
    """Luminária pendente de sinuca: barra de madeira com 3 cúpulas verdes."""
    x, y, z = pos
    objs = [U.caixa("LM_Barra", (1.6, 0.09, 0.07), (0, 0, 0), M["mogno_tabela"], col,
                    chanfro=0.01)]
    perfil = [(0.03, 0.0), (0.04, -0.01), (0.12, -0.12), (0.19, -0.2), (0.185, -0.205),
              (0.115, -0.125), (0.035, -0.015), (0.025, -0.005)]
    for k in (-1, 0, 1):
        c = U.torneado("LM_Cupula", perfil, (k * 0.55, 0, -0.035), M["cupula_verde"], col, seg=28)
        objs.append(c)
        objs.append(U.esfera("LM_Lampada", 0.045, (k * 0.55, 0, -0.14), M["lampada"], col, 16, 8))
    for s in (-1, 1):
        objs.append(U.cilindro("LM_Corrente", 0.005, altura_teto - z, (s * 0.6, 0,
                               (altura_teto - z) / 2), M["metal_preto"], col, vert=6))
    g = U.juntar(objs, "LuminariaMesa")
    g.location = (x, y, z)
    return [g]


def eletroduto(pontos, M, col, raio=0.012):
    """Cano de luz aparente passando pelos pontos (com conduletes nas curvas)."""
    from mathutils import Vector
    objs = []
    for a, b in zip(pontos[:-1], pontos[1:]):
        va, vb = Vector(a), Vector(b)
        d = vb - va
        meio = (va + vb) / 2
        c = U.cilindro("Eletroduto", raio, d.length, meio, M["eletroduto"], col, vert=10)
        c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        objs.append(c)
    for p in pontos[1:-1]:
        objs.append(U.caixa("Condulete", (0.05, 0.05, 0.05), p, M["eletroduto"], col,
                            chanfro=0.006))
    return objs


def tomada(pos, rot_z, M, col):
    objs = [U.caixa("Tomada", (0.08, 0.03, 0.12), (0, 0, 0), M["caixa_luz"], col, chanfro=0.006),
            U.cilindro("Tomada_Furo", 0.018, 0.004, (0, -0.016, 0.02), M["tinta_preta"], col,
                       vert=12, rot=(PI / 2, 0, 0))]
    g = U.juntar(objs, "Tomada")
    g.rotation_euler[2] = rot_z
    g.location = pos
    return [g]
