"""Mesa de sinuca de bar, estilo mogno com redes de crochê (referência: foto 2).

Origem: centro do pano, no chão. Eixo X = comprimento, Y = largura, Z = altura.
As medidas da física ficam no jogo (game/src/fisica/constantes.ts); aqui é visual.
"""

import math

import bmesh
import bpy
from mathutils import Vector

import util as U

# --- Medidas (metros) -------------------------------------------------------
PANO_X, PANO_Y = 2.20, 1.10          # área de jogo (de borracha a borracha)
H = 0.80                             # altura do pano
R_BOLA = 0.027                       # bola Ø 54 mm
BORRACHA = 0.045                     # largura da borracha (tabela de borracha)
MADEIRA = 0.13                       # largura da tabela de madeira
TOPO = H + 0.040                     # altura do topo da tabela
EXT_X = PANO_X / 2 + BORRACHA + MADEIRA   # meia-largura externa
EXT_Y = PANO_Y / 2 + BORRACHA + MADEIRA
R_CACAPA_CANTO = 0.062
R_CACAPA_MEIO = 0.066
SAIA_ALT = 0.22                      # altura da saia abaixo da tabela

# centros das 6 caçapas (levemente para fora da área de jogo)
CACAPAS = [
    (-PANO_X / 2 - 0.022, -PANO_Y / 2 - 0.022, R_CACAPA_CANTO),
    (0.0, -PANO_Y / 2 - 0.040, R_CACAPA_MEIO),
    (PANO_X / 2 + 0.022, -PANO_Y / 2 - 0.022, R_CACAPA_CANTO),
    (-PANO_X / 2 - 0.022, PANO_Y / 2 + 0.022, R_CACAPA_CANTO),
    (0.0, PANO_Y / 2 + 0.040, R_CACAPA_MEIO),
    (PANO_X / 2 + 0.022, PANO_Y / 2 + 0.022, R_CACAPA_CANTO),
]

# Marcas da sinuca brasileira (escala da mesa de bar)
LINHA_SAIDA = -PANO_X / 2 + PANO_X / 5      # linha da meia-lua
RAIO_D = 0.18
MARCAS = {
    "amarela": (LINHA_SAIDA, -RAIO_D),
    "marrom": (LINHA_SAIDA, 0.0),
    "verde": (LINHA_SAIDA, RAIO_D),
    "azul": (0.0, 0.0),
    "rosa": (PANO_X / 4, 0.0),
    "vermelha": (PANO_X / 4 + 0.17, 0.0),
    "preta": (PANO_X / 2 - 0.20, 0.0),
}
CORES_BOLAS = {
    "branca": "#f4f1e6", "vermelha": "#c4161c", "amarela": "#f2c40f", "verde": "#13803c",
    "marrom": "#6b3a1e", "azul": "#1546a8", "rosa": "#f07aa8", "preta": "#121212",
}


def _cortadores_cacapas(col, folga=0.0, alt=0.6, z=H):
    cs = []
    for i, (x, y, r) in enumerate(CACAPAS):
        cs.append(U.cilindro(f"_corte{i}", r + folga, alt, (x, y, z), None, col, vert=32))
    return cs


def _furar_cacapas(obj, col, folga=0.0):
    for c in _cortadores_cacapas(col, folga):
        U.furar(obj, c)


def _borracha(nome, x0, x1, lado, eixo, mat, col):
    """Borracha da tabela: perfil triangular extrudado de x0 a x1.
    eixo='x' → tabela comprida; lado ±1 indica de que lado da mesa."""
    perfil = [(0.000, H + 0.000), (BORRACHA, H + 0.000), (BORRACHA, TOPO),
              (0.004, TOPO), (0.000, TOPO - 0.008), (-0.002, H + 0.026), (0.010, H + 0.004)]
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    meia = (PANO_Y if eixo == "x" else PANO_X) / 2
    secoes = []
    for t in (x0, x1):
        sec = []
        for d, z in perfil:
            off = meia + d
            if eixo == "x":
                sec.append(bm.verts.new((t, lado * off, z)))
            else:
                sec.append(bm.verts.new((lado * off, t, z)))
        secoes.append(sec)
    n = len(perfil)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((secoes[0][i], secoes[0][j], secoes[1][j], secoes[1][i]))
    bm.faces.new(secoes[0])
    bm.faces.new(list(reversed(secoes[1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(nome, me)
    col.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def construir(col, M):
    """Constrói a mesa. M = dicionário de materiais. Devolve lista de objetos."""
    partes = []

    # 1. Base do pano (ardósia coberta de feltro) com os furos das caçapas
    pano = U.caixa("Mesa_Pano", (2 * EXT_X - 0.06, 2 * EXT_Y - 0.06, 0.05),
                   (0, 0, H - 0.025), M["pano"], col)
    _furar_cacapas(pano, col)
    U.aplicar_transform(pano)
    U.uv_mundo(pano, 0.5)
    partes.append(pano)

    # 2. Borrachas (6 trechos entre caçapas)
    jx = PANO_X / 2 + 0.06
    trechos = [
        ("S_E", -jx, 0.0, -1, "x"), ("S_D", 0.0, jx, -1, "x"),
        ("N_E", -jx, 0.0, 1, "x"), ("N_D", 0.0, jx, 1, "x"),
        ("O", -PANO_Y / 2 - 0.06, PANO_Y / 2 + 0.06, -1, "y"),
        ("L", -PANO_Y / 2 - 0.06, PANO_Y / 2 + 0.06, 1, "y"),
    ]
    borrachas = []
    for nome, a, b, lado, eixo in trechos:
        borrachas.append(_borracha(f"Mesa_Borracha_{nome}", a, b, lado, eixo, M["pano"], col))
    borr = U.juntar(borrachas, "Mesa_Borrachas")
    _furar_cacapas(borr, col, folga=0.012)
    U.uv_mundo(borr, 0.5)
    partes.append(borr)

    # 3. Tabela de madeira (moldura) com chanfro e furos das caçapas
    externo = U.caixa("Mesa_Tabela", (2 * EXT_X, 2 * EXT_Y, 0.075),
                      (0, 0, TOPO - 0.0375), M["mogno_tabela"], col, chanfro=0.012, seg=3)
    interno = U.caixa("_interno", (PANO_X + 2 * BORRACHA, PANO_Y + 2 * BORRACHA, 0.3),
                      (0, 0, TOPO), None, col)
    U.furar(externo, interno)
    _furar_cacapas(externo, col, folga=0.006)
    U.aplicar_transform(externo)
    U.uv_mundo(externo, 0.8)
    partes.append(externo)

    # 4. Losangos de madrepérola nas tabelas (marcadores de mira)
    diamantes = []
    zd = TOPO + 0.0008
    yd = PANO_Y / 2 + BORRACHA + MADEIRA * 0.5
    xd = PANO_X / 2 + BORRACHA + MADEIRA * 0.5
    for k in (1, 2, 3):
        for s in (-1, 1):
            for meio in (-1, 1):
                x = meio * (PANO_X / 8) * k
                diamantes.append(U.caixa(f"Mesa_Diamante_{k}{s}{meio}", (0.012, 0.012, 0.0015),
                                         (x, s * yd, zd), M["madreperola"], col,
                                         rot=(0, 0, math.pi / 4)))
        for s in (-1, 1):
            y = (k - 2) * PANO_Y / 4
            diamantes.append(U.caixa(f"Mesa_DiamanteC_{k}{s}", (0.012, 0.012, 0.0015),
                                     (s * xd, y, zd), M["madreperola"], col,
                                     rot=(0, 0, math.pi / 4)))
    partes.append(U.juntar(diamantes, "Mesa_Diamantes"))

    # 5. Saia: tábuas entre as caçapas, com recorte nos cantos e no meio
    #    para as redes de crochê ficarem à mostra (como na foto 2)
    saia = []
    z_saia = TOPO - 0.075 - SAIA_ALT / 2
    esp = 0.035
    plano_y = EXT_Y - 0.03          # face das tábuas compridas
    plano_x = EXT_X - 0.03          # face das tábuas das cabeceiras
    canto_x = PANO_X / 2 + 0.022 - 0.095
    canto_y = PANO_Y / 2 + 0.022 - 0.095
    meio = 0.095
    for s in (-1, 1):
        for a, b in ((-canto_x, -meio), (meio, canto_x)):
            cx, comp = (a + b) / 2, b - a
            saia.append(U.caixa(f"Mesa_Saia_{s}{cx:.1f}", (comp, esp, SAIA_ALT),
                                (cx, s * plano_y, z_saia), M["mogno"], col, chanfro=0.006))
            saia.append(U.caixa(f"Mesa_Friso_{s}{cx:.1f}", (comp - 0.08, 0.01, SAIA_ALT - 0.08),
                                (cx, s * (plano_y + esp / 2 + 0.004), z_saia),
                                M["mogno_tabela"], col, chanfro=0.004))
        comp = 2 * canto_y
        saia.append(U.caixa(f"Mesa_SaiaC_{s}", (esp, comp, SAIA_ALT),
                            (s * plano_x, 0, z_saia), M["mogno"], col, chanfro=0.006))
        saia.append(U.caixa(f"Mesa_FrisoC_{s}", (0.01, comp - 0.08, SAIA_ALT - 0.08),
                            (s * (plano_x + esp / 2 + 0.004), 0, z_saia),
                            M["mogno_tabela"], col, chanfro=0.004))
    # estrutura interna escondida que segura a ardósia (longe das redes)
    saia.append(U.caixa("Mesa_Estrutura", (1.90, 0.84, SAIA_ALT),
                        (0, 0, z_saia), M["mogno"], col))
    s_obj = U.juntar(saia, "Mesa_Saia")
    U.aplicar_transform(s_obj)
    U.uv_mundo(s_obj, 0.8)
    partes.append(s_obj)

    # 6. Pernas grossas com losango em relevo e pé de borracha
    alt_perna = z_saia - SAIA_ALT / 2
    pernas = []
    for i, (sx, sy) in enumerate([(1, 1), (1, -1), (-1, 1), (-1, -1)]):
        px, py = sx * 0.90, sy * (plano_y - 0.075)
        pernas.append(U.caixa(f"Perna{i}", (0.16, 0.16, alt_perna - 0.06),
                              (px, py, 0.06 + (alt_perna - 0.06) / 2), M["mogno"], col,
                              chanfro=0.01))
        pernas.append(U.caixa(f"Perna{i}_Capitel", (0.20, 0.20, 0.05),
                              (px, py, alt_perna - 0.025), M["mogno_tabela"], col, chanfro=0.008))
        pernas.append(U.caixa(f"Perna{i}_Base", (0.20, 0.20, 0.06),
                              (px, py, 0.09), M["mogno_tabela"], col, chanfro=0.008))
        pernas.append(U.caixa(f"Perna{i}_Pe", (0.21, 0.21, 0.06), (px, py, 0.03),
                              M["borracha_preta"], col, chanfro=0.01))
        # losangos em relevo nas 4 faces
        zm = 0.06 + (alt_perna - 0.06) / 2
        for k, (dx, dy) in enumerate([(1, 0), (-1, 0), (0, 1), (0, -1)]):
            rot = (0, math.pi / 4, 0) if dx else (math.pi / 4, 0, 0)
            pernas.append(U.caixa(f"Perna{i}_Losango{k}", (0.07, 0.07, 0.07),
                                  (px + dx * 0.068, py + dy * 0.068, zm), M["mogno_tabela"],
                                  col, rot=rot, chanfro=0.004))
    p_obj = U.juntar(pernas, "Mesa_Pernas")
    U.aplicar_transform(p_obj)
    U.uv_mundo(p_obj, 0.8)
    partes.append(p_obj)

    # 7. Bocas das caçapas (forro de couro) e redes de crochê com franja
    redes, bocas = [], []
    for i, (x, y, r) in enumerate(CACAPAS):
        bocas.append(U.cilindro(f"Boca{i}", r + 0.004, 0.09, (x, y, TOPO - 0.045),
                                M["couro"], col, vert=32, tampa=False))
        rede = U.cilindro(f"Rede{i}", r + 0.002, 0.18, (x, y, TOPO - 0.09 - 0.09),
                          M["croche"], col, vert=22, raio2=0.024, tampa=False)
        # subdivide e transforma em malha vazada (crochê)
        me = rede.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges
                                             if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.01],
                                  cuts=9)
        # leve barriga na rede
        for v in bm.verts:
            t = (v.co.z + 0.09) / 0.18
            barriga = 1 + 0.15 * math.sin(math.pi * (1 - t))
            v.co.x *= barriga
            v.co.y *= barriga
        bm.to_mesh(me)
        bm.free()
        w = rede.modifiers.new("Croche", "WIREFRAME")
        w.thickness = 0.0025
        w.use_even_offset = True
        U.aplicar_modificadores(rede)
        redes.append(rede)
        # franja (pompom) embaixo
        zf = TOPO - 0.09 - 0.18 - 0.01
        redes.append(U.cilindro(f"Franja{i}", 0.022, 0.07, (x, y, zf - 0.03), M["croche"], col,
                                vert=12, raio2=0.008))
        redes.append(U.esfera(f"Nó{i}", 0.014, (x, y, zf + 0.01), M["croche"], col, 10, 6))
    partes.append(U.juntar(bocas, "Mesa_Bocas"))
    partes.append(U.juntar(redes, "Mesa_Redes"))

    # 8. Linha de saída, meia-lua e marcas pintadas no pano
    marcas = []
    zl = H + 0.0006
    marcas.append(U.caixa("Linha_Saida", (0.003, PANO_Y, 0.0008), (LINHA_SAIDA, 0, zl),
                          M["giz_branco"], col))
    me = bpy.data.meshes.new("MeiaLua")
    bm = bmesh.new()
    pts_ext, pts_int = [], []
    for k in range(33):
        a = math.pi / 2 + math.pi * k / 32
        pts_ext.append(bm.verts.new((LINHA_SAIDA + (RAIO_D + 0.0015) * math.cos(a),
                                     (RAIO_D + 0.0015) * math.sin(a), zl)))
        pts_int.append(bm.verts.new((LINHA_SAIDA + (RAIO_D - 0.0015) * math.cos(a),
                                     (RAIO_D - 0.0015) * math.sin(a), zl)))
    for k in range(32):
        bm.faces.new((pts_int[k], pts_int[k + 1], pts_ext[k + 1], pts_ext[k]))
    bm.to_mesh(me)
    bm.free()
    ml = bpy.data.objects.new("MeiaLua", me)
    col.objects.link(ml)
    ml.data.materials.append(M["giz_branco"])
    marcas.append(ml)
    for nome, (x, y) in MARCAS.items():
        marcas.append(U.cilindro(f"Marca_{nome}", 0.006, 0.0008, (x, y, zl), M["giz_branco"],
                                 col, vert=12))
    partes.append(U.juntar(marcas, "Mesa_Marcas"))

    # 9. Plaquinha do fabricante (inventado) e cofre de ficha
    face_y = plano_y + esp / 2 + 0.009
    placa = U.caixa("Placa_Fab", (0.20, 0.004, 0.07), (0.55, -(face_y + 0.002), z_saia + 0.02),
                    M["placa_branca"], col, chanfro=0.0015)
    t1 = U.texto("Placa_Txt", "BILHARES\nSÃO JORGE", 0.022, (0.55, -(face_y + 0.0045),
                 z_saia + 0.02), M["tinta_preta"], col, espessura=0.0005)
    face_x = plano_x + esp / 2
    cofre = U.caixa("Cofre", (0.07, 0.20, 0.11), (-(face_x + 0.035), 0, z_saia + 0.01),
                    M["inox"], col, chanfro=0.006)
    fenda = U.caixa("Cofre_Fenda", (0.004, 0.03, 0.004), (-(face_x + 0.071), 0, z_saia + 0.045),
                    M["borracha_preta"], col)
    t2 = U.texto("Cofre_Txt", "FICHA R$ 2", 0.018, (-(face_x + 0.0715), 0, z_saia - 0.01),
                 M["tinta_preta"], col, rot=(math.pi / 2, 0, -math.pi / 2), espessura=0.0005)
    partes.append(U.juntar([placa, t1, cofre, fenda, t2], "Mesa_Placas"))
    return partes


def bolas(col, M):
    """Bolas na posição inicial da sinuca brasileira (só para o render de prévia)."""
    objs = []
    z = H + R_BOLA
    for nome, (x, y) in MARCAS.items():
        objs.append(U.esfera(f"Bola_{nome}", R_BOLA, (x, y, z), M[f"bola_{nome}"], col, 32, 16))
    objs.append(U.esfera("Bola_branca", R_BOLA, (LINHA_SAIDA - 0.08, 0.06, z),
                         M["bola_branca"], col, 32, 16))
    return objs


def taco(nome, comp, pos, rot, M, col):
    """Taco de sinuca: ponteira azul, virola branca, madeira clara e cabo escuro."""
    perfil = [(0.0, 0.0), (0.0145, 0.0), (0.0145, 0.03), (0.014, 0.45), (0.0125, 0.47),
              (0.012, 0.75), (0.0105, comp - 0.035), (0.0065, comp - 0.03),
              (0.0065, comp - 0.012), (0.0062, comp - 0.01), (0.006, comp)]
    mats = [M["borracha_preta"], M["cabo_taco"], M["cabo_taco"], M["anel_taco"],
            M["madeira_clara"], M["madeira_clara"], M["madeira_clara"], M["madeira_clara"],
            M["virola"], M["giz_azul"]]
    idx_mats = list(dict.fromkeys(mats))
    obj = U.torneado(nome, perfil, (0, 0, 0), idx_mats, col, seg=14,
                     mats=[idx_mats.index(m) for m in mats])
    obj.location = pos
    obj.rotation_euler = rot
    return obj
