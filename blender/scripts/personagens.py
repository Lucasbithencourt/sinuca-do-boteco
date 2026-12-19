"""Personagens jogáveis: importa os modelos, cria esqueleto, pesos, animações de
sinuca e acessórios, e exporta um .glb por personagem para o jogo.

Rodar:
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \\
      --python blender/scripts/personagens.py            (todos)
  ... --python blender/scripts/personagens.py -- sapo    (só um)

Convenção: personagem olhando para -Y, esquerda = +X, cima = +Z, pés em z=0.
Animações exportadas: Parado, Mirando, Tacada, Comemorando, Lamentando, Andando.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(__file__))
import rig as R  # noqa: E402
import util as U  # noqa: E402

ORIGINAIS = os.path.join(U.RAIZ, "blender", "modelos_originais")
SAIDA = os.path.join(U.RAIZ, "game", "public", "models", "personagens")
RENDERS = os.path.join(U.RAIZ, "blender", "renders")

ALTURA_MESA = 0.80   # pano
CENTRO_BOLA = 0.827  # altura do centro da bola
COMP_TACO = 1.45
TACO_REPOUSO = (0.0, -0.6, 1.0)  # ponta do taco na pose de repouso


# --------------------------------------------------------------------------
# Utilidades de importação
# --------------------------------------------------------------------------

def limpar_cena():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def importar(arq):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=arq)
    novos = [o for o in bpy.data.objects if o not in antes]
    malhas = [o for o in novos if o.type == "MESH"]
    # assa transformações (o Sketchfab põe nós com rotação/escala)
    for o in malhas:
        o.data.transform(o.matrix_world)
    for o in malhas:
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    for o in novos:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    return malhas


def escalar(malhas, s, desloc=(0, 0, 0)):
    M = Matrix.Translation(desloc) @ Matrix.Scale(s, 4)
    for o in malhas:
        o.data.transform(M)


def reduzir_imagens(lado=1024):
    for img in list(bpy.data.images):
        if img.size[0] > lado:
            img.scale(lado, lado)
        if img.channels != 4 and img.size[0] > 0:
            # WebP não aceita imagem de 1 canal: converte para RGBA
            w, h = img.size
            px = np.empty(w * h * img.channels, dtype=np.float32)
            img.pixels.foreach_get(px)
            px = px.reshape(-1, img.channels)
            rgba = np.ones((w * h, 4), dtype=np.float32)
            rgba[:, :3] = px[:, :1] if img.channels == 1 else px[:, :3]
            nova = bpy.data.images.new(img.name + "_rgba", w, h, alpha=True)
            nova.colorspace_settings.name = img.colorspace_settings.name
            nova.pixels.foreach_set(rgba.ravel())
            nova.pack()
            img.user_remap(nova)


def imagem_base(mat):
    """Nó de imagem ligado à Base Color do material."""
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            ent = n.inputs["Base Color"]
            if ent.links:
                no = ent.links[0].from_node
                while no.type != "TEX_IMAGE" and no.inputs and any(i.links for i in no.inputs):
                    no = next(i.links[0].from_node for i in no.inputs if i.links)
                return no if no.type == "TEX_IMAGE" else None
    return None


def cor_media(img):
    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    return px[:, :3].mean(axis=0)


def tingivel(mat, clarear=0.82):
    """Transforma a textura de cor em tons de cinza claros, para o jogo
    pintar com qualquer cor (cor final = cinza × cor escolhida).
    Devolve a cor média original (vira a cor padrão)."""
    no = imagem_base(mat)
    if not no:
        return None
    img = no.image
    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    media = px[:, :3].mean(axis=0)
    lum = px[:, :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    lum = lum / max(lum.mean(), 1e-4) * clarear
    px[:, 0] = px[:, 1] = np.clip(lum, 0, 1)
    # azul 0,5% diferente: senão o exportador grava 1 canal e o WebP recusa
    px[:, 1] = np.clip(lum * 0.985, 0, 1)
    px[:, 2] = np.clip(lum * 0.96, 0, 1)
    # imagem nova (RGBA de verdade): a original pode ser PNG de 1 canal
    nova = bpy.data.images.new(img.name + "_tinta", img.size[0], img.size[1], alpha=True)
    nova.colorspace_settings.name = img.colorspace_settings.name
    nova.pixels.foreach_set(px.ravel())
    nova.pack()
    no.image = nova
    return media


# --------------------------------------------------------------------------
# Pesos automáticos por distância aos ossos (estável em malhas com várias peças)
# --------------------------------------------------------------------------

def _dist_segmento(P, A, B):
    AB = B - A
    t = np.clip(((P - A) @ AB) / max(AB @ AB, 1e-9), 0, 1)
    proj = A + t[:, None] * AB
    return np.linalg.norm(P - proj, axis=1)


def pesar(obj, arm, rigidos=None, lado_tol=0.02, potencia=5, max_ossos=3, excluir=(), regioes=None):
    """rigidos: {indice_material: osso} -> peças presas 100% a um osso.
    regioes: {nome_do_grupo_de_vertices: [ossos permitidos]} -> restringe pesos."""
    rigidos = rigidos or {}
    me = obj.data
    P = np.array([v.co[:] for v in me.vertices])
    ossos = [b for b in arm.data.bones if b.use_deform and b.name not in excluir]
    permitido = np.ones((len(P), len(ossos)), dtype=bool)
    if regioes:
        for gnome, lista in regioes.items():
            g = obj.vertex_groups.get(gnome)
            if not g:
                continue
            idx = [v.index for v in me.vertices for e in v.groups if e.group == g.index and e.weight > 0.5]
            mask = np.array([b.name in lista for b in ossos])
            permitido[idx] = mask
        for g in list(obj.vertex_groups):
            obj.vertex_groups.remove(g)
    D = np.zeros((len(P), len(ossos)))
    for j, b in enumerate(ossos):
        A = np.array(b.head_local[:])
        B = np.array(b.tail_local[:])
        d = _dist_segmento(P, A, B)
        # osso de um lado não puxa vértice do outro lado
        if b.name.endswith(".L"):
            d = np.where(P[:, 0] < -lado_tol, 1e3, d)
        elif b.name.endswith(".R"):
            d = np.where(P[:, 0] > lado_tol, 1e3, d)
        D[:, j] = d
    D = np.where(permitido, D, 1e3)
    W = 1.0 / np.power(D + 1e-3, potencia)
    # mantém só os ossos mais próximos
    corte = np.sort(W, axis=1)[:, -max_ossos][:, None]
    W = np.where(W >= corte, W, 0)
    W /= W.sum(axis=1, keepdims=True)

    # material de cada vértice (pelo primeiro polígono que o usa)
    mat_v = np.full(len(P), -1)
    for p in me.polygons:
        for vi in p.vertices:
            if mat_v[vi] < 0:
                mat_v[vi] = p.material_index

    grupos = {b.name: obj.vertex_groups.new(name=b.name) for b in arm.data.bones if b.use_deform}
    nomes = [b.name for b in ossos]
    for i in range(len(P)):
        if mat_v[i] in rigidos:
            grupos[rigidos[mat_v[i]]].add([i], 1.0, "REPLACE")
            continue
        for j in np.nonzero(W[i])[0]:
            grupos[nomes[j]].add([i], float(W[i, j]), "REPLACE")
    mod = obj.modifiers.new("Esqueleto", "ARMATURE")
    mod.object = arm
    obj.parent = arm


def prender(obj, arm, osso):
    """Peça rígida (acessório, taco) presa a um osso."""
    obj.vertex_groups.clear()
    g = obj.vertex_groups.new(name=osso)
    g.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Esqueleto", "ARMATURE")
    mod.object = arm
    obj.parent = arm


# --------------------------------------------------------------------------
# Esqueleto padrão de humanoide (posições vêm de cada personagem)
# --------------------------------------------------------------------------

def esqueleto_humano(nome, J, col):
    """J: dicionário de articulações (Vector) do personagem."""
    def esp(v):  # espelha L -> R
        return Vector((-v.x, v.y, v.z))

    def lado_(chave_, lado):
        if f"{chave_}.{lado}" in J:
            return J[f"{chave_}.{lado}"]
        return J[chave_] if lado == "L" else esp(J[chave_])

    ossos = [
        ("Root", (0, 0, 0), (0, 0.25, 0), None, False, None),
        ("Hips", J["quadril"], J["coluna"], "Root", True, (0, -1, 0)),
        ("Spine", J["coluna"], J["peito"], "Hips", True, (0, -1, 0)),
        ("Chest", J["peito"], J["pescoco"], "Spine", True, (0, -1, 0)),
        ("Neck", J["pescoco"], J["cabeca"], "Chest", True, (0, -1, 0)),
        ("Head", J["cabeca"], J["topo"], "Neck", True, (0, -1, 0)),
    ]
    def base_dedos(lado):
        if "base_dedos" in J or f"base_dedos.{lado}" in J:
            return lado_("base_dedos", lado)
        return lado_("pulso", lado).lerp(lado_("dedos", lado), 0.5)

    for lado in ("L", "R"):
        def f(k):
            return lado_(k, lado)
        ossos += [
            (f"Shoulder.{lado}", f("clavicula"), f("ombro"), "Chest", True, (0, 0, 1)),
            (f"UpperArm.{lado}", f("ombro"), f("cotovelo"), f"Shoulder.{lado}", True, (0, 0, 1)),
            (f"LowerArm.{lado}", f("cotovelo"), f("pulso"), f"UpperArm.{lado}", True, (0, 0, 1)),
            (f"Hand.{lado}", f("pulso"), base_dedos(lado), f"LowerArm.{lado}", True, (0, 0, 1)),
            (f"Fingers.{lado}", base_dedos(lado), f("dedos"), f"Hand.{lado}", True, (0, 0, 1)),
            (f"Thigh.{lado}", f("coxa"), f("joelho"), "Hips", True, (0, -1, 0)),
            (f"Shin.{lado}", f("joelho"), f("tornozelo"), f"Thigh.{lado}", True, (0, -1, 0)),
            (f"Foot.{lado}", f("tornozelo"), f("ponta_pe"), f"Shin.{lado}", True, (0, 0, 1)),
        ]
    # O taco é um osso: o jogo lê a ponta dele (cabeça do osso) para alinhar a tacada
    ossos.append(("Taco", TACO_REPOUSO, (TACO_REPOUSO[0], TACO_REPOUSO[1] + COMP_TACO, TACO_REPOUSO[2]),
                  "Root", True, (0, 0, 1)))
    return R.criar_armadura(nome, ossos, col)


# --------------------------------------------------------------------------
# Animações de sinuca (iguais para todos; usam as medidas do personagem)
# --------------------------------------------------------------------------

def _n(*v):
    return Vector(v).normalized()


def poses(arm, C):
    """Poses de sinuca. C: medidas do personagem (ver SAPO_POSTURA).
    Mãos: a palma é a face -Z local do osso Hand; `curl` negativo fecha os dedos."""
    elev = math.radians(C.get("elev_taco", 4))
    b = _n(0, math.cos(elev), math.sin(elev))  # direção da ponta para o cabo
    T = Vector(C["ponta_mira"])                 # ponta do taco encostando na branca

    def punho_para(ponto, hd, n, a, lat):
        """Onde fica o pulso para o `ponto` ficar dentro da mão."""
        return Vector(ponto) - Vector(hd).normalized() * a - Vector(n).normalized() * lat

    pe_L0 = Vector((C["largura_pes"], C.get("y_pes", 0), C["tornozelo"]))
    pe_R0 = Vector((-C["largura_pes"], C.get("y_pes", 0), C["tornozelo"]))
    cf = C.get("curl_fator", 1.0)

    def pernas(pL, pR, poloL=(0.1, -1, 0.1), poloR=(-0.1, -1, 0.1)):
        d = {}
        d.update(R.ik("Thigh.L", "Shin.L", pL, poloL))
        d.update(R.ik("Thigh.R", "Shin.R", pR, poloR))
        return d

    pes_retos = {"Foot.L": (0.15, -1, -0.3), "Foot.R": (-0.15, -1, -0.3)}

    # mão direita segurando o taco em pé (ponteira para cima)
    def segura_em_pe(c, inclina=(0, 0, 0)):
        hd = _n(0, -1, -0.12)
        n = Vector((1, 0, 0))
        w = punho_para(c, hd, n, C["mao_a"], C["mao_lat"])
        u = (Vector((0, 0, 1)) + Vector(inclina)).normalized()  # para onde aponta a ponteira
        base = Vector(c) - u * ((Vector(c).z - 0.005) / u.z)
        d = R.ik("UpperArm.R", "LowerArm.R", w, (-0.5, 0.6, -0.4))
        d["Hand.R"] = tuple(hd)
        return d, {"Hand.R": tuple(n)}, {"Taco": tuple(base + u * COMP_TACO)}, {"Taco": tuple(-u)}

    braco_L_solto = {"Shoulder.L": (1, 0, -0.4), "UpperArm.L": (0.18, 0.02, -1),
                     "LowerArm.L": (0.1, -0.2, -1), "Hand.L": (0.05, -0.1, -1)}

    # ---------------- Parado ----------------
    def parado(resp=0.0, peso=0.0):
        c = Vector(C["mao_parado"]) + Vector((0, 0, resp * 0.01))
        dB, pal, pos, dT = segura_em_pe(c, (0.04, -0.02, 0))
        d = {"Hips": (peso * 2, -0.02, 1), "Spine": (0, -0.03, 1), "Chest": (0, -0.02 + resp * 0.04, 1),
             "Neck": (0, -0.04, 1), "Head": (0, -0.02 - resp * 0.03, 1),
             "Shoulder.R": (-1, 0, -0.4), **braco_L_solto, **pes_retos, **dB, **dT}
        d.update(pernas(pe_L0, pe_R0))
        return {"loc": {"Hips": (peso, 0, -0.012 - resp * 0.006)}, "dir": d, "palma": pal, "pos": pos,
                "curl": {"Fingers.R": -80 * cf, "Fingers.L": -25 * cf}}

    # ---------------- Mirando / Tacada ----------------
    def mirando(recuo=0.0, resp=0.0):
        ponte = T + b * C["dist_ponte"]
        pegada = T + b * (C["dist_pegada"] + recuo)
        # mão da ponte: espalmada no pano, dedos para frente
        hdL = _n(*C["mao_ponte_dir"])
        nL = Vector((0, 0, -1))
        wL = ponte - hdL * C["ponte_a"] + Vector(C["ponte_desloc"])
        # mão do taco: pendurada, palma para dentro, dedos fechados no taco
        hdR = _n(*C.get("mao_pegada_dir", (0, 0.25, -1)))
        nR = Vector(C.get("palma_pegada", (1, 0, 0)))
        wR = punho_para(pegada, hdR, nR, C["mao_a"], C["mao_lat"])
        d = {
            "Hips": _n(0, -C["incl"][0], 1), "Spine": _n(0, -C["incl"][1], 1),
            "Chest": _n(-0.1, -C["incl"][2], 1 + resp * 0.05),
            "Neck": _n(-0.08, -C["incl"][3], 1), "Head": _n(-0.18, -C["incl"][4], 1),
            "Shoulder.L": (1, -0.45, -0.25), "Shoulder.R": (-1, 0.1, -0.15),
            "Hand.L": tuple(hdL), "Hand.R": tuple(hdR),
            "Foot.L": C.get("pe_dir_mira", ((0.35, -1, -0.25),))[0],
            "Foot.R": C.get("pe_dir_mira", (None, (-0.8, -0.6, -0.25)))[1],
        }
        giro = math.radians(C.get("giro_mira", 0))
        if giro:
            d["Root"] = (-math.sin(giro), math.cos(giro), 0)
        d.update(R.ik("UpperArm.L", "LowerArm.L", wL, (0.6, 0.1, 0.8)))
        d.update(R.ik("UpperArm.R", "LowerArm.R", wR, (-0.3, 1, 0.6)))
        d.update(pernas(Vector(C["pe_mira_L"]), Vector(C["pe_mira_R"]), (0.1, -1, 0.1), (-0.4, -1, 0.1)))
        d["Taco"] = tuple(b)
        return {"loc": {"Hips": C["quadril_mira"]}, "dir": d,
                "palma": {"Hand.L": tuple(nL), "Hand.R": tuple(nR)},
                "pos": {"Taco": tuple(T + b * recuo)},
                "giro": {"Neck": C.get("giro_cabeca", 0) * 0.45, "Head": C.get("giro_cabeca", 0) * 0.55},
                "curl": {"Fingers.R": -80 * cf, "Fingers.L": -12 * cf}}

    # ---------------- Comemorando ----------------
    def comemorando(alto=0.0, soco=0.0):
        hd = _n(-0.15, 0.05, 1)
        n = Vector((1, 0, 0))
        punho = Vector(C["punho_alto"]) + Vector((0, 0, alto * 0.04))
        c = punho + hd * C["mao_a"] + n * C["mao_lat"]
        u = _n(-0.35, 0.3, 0.9)  # ponteira para cima e para trás
        d = {"Hips": (0, 0.02, 1), "Spine": (0, 0.06, 1), "Chest": (0, 0.1 + alto * 0.05, 1),
             "Neck": (0, 0.05, 1), "Head": (0.05, 0.25, 1),
             "Shoulder.L": (1, 0, -0.1), "Shoulder.R": (-1, 0, 0.15),
             "UpperArm.L": _n(0.85, -0.15, -0.45 + soco * 0.7), "LowerArm.L": _n(0.05, -0.35, 1),
             "Hand.L": _n(0, -0.15, 1), "Hand.R": tuple(hd), **pes_retos, "Taco": tuple(-u)}
        d.update(R.ik("UpperArm.R", "LowerArm.R", punho, (-1, 0.3, -0.3)))
        up = Vector((0, 0, alto * 0.05))
        d.update(pernas(pe_L0 + up, pe_R0 + up))
        return {"loc": {"Root": (0, 0, alto * 0.12), "Hips": (0, 0, -0.03 * (1 - alto))}, "dir": d,
                "palma": {"Hand.R": tuple(n), "Hand.L": (0, 1, 0)},
                "pos": {"Taco": tuple(c + u * 0.5)},
                "curl": {"Fingers.R": -85 * cf, "Fingers.L": -95 * cf}}

    # ---------------- Lamentando (mão no rosto) ----------------
    centro_rosto = Vector(C["rosto"])
    hd_rosto = R.dir_no_osso("Head", (-1, -0.1, 0.3))
    n_rosto = R.dir_no_osso("Head", (0, 1, 0))
    centro = R.no_osso("Head", centro_rosto)

    def punho_rosto(arm_):
        return centro(arm_) - hd_rosto(arm_).normalized() * C["mao_a"] - n_rosto(arm_).normalized() * 0.03

    def lamentando(bal=0.0):
        c = Vector(C["mao_parado"])
        dB, pal, pos, dT = segura_em_pe(c, (0.06, -0.04, 0))
        d = {"Hips": (0, 0.03, 1), "Spine": (0, -0.05, 1), "Chest": (0, -0.25, 1),
             "Neck": (bal * 0.15, -0.55, 1), "Head": (bal * 0.35, -0.75, 1),
             "Shoulder.L": (1, -0.2, -0.1), "Shoulder.R": (-1, 0, -0.5),
             "Hand.L": hd_rosto, **pes_retos, **dB, **dT}
        d.update(R.ik("UpperArm.L", "LowerArm.L", punho_rosto, (1, 0.1, -0.7)))
        d.update(pernas(pe_L0, pe_R0))
        return {"loc": {"Hips": (0, 0, -0.02)}, "dir": d,
                "palma": {**pal, "Hand.L": n_rosto}, "pos": pos,
                "curl": {"Fingers.R": -80 * cf, "Fingers.L": -15 * cf}}

    # ---------------- Andando ----------------
    def andando(fase):
        s = math.sin(fase * 2 * math.pi)
        co = math.cos(fase * 2 * math.pi)
        p = C["passo"]
        pL = Vector((C["largura_pes"], -s * p, C["tornozelo"] + max(0, co) * 0.06))
        pR = Vector((-C["largura_pes"], s * p, C["tornozelo"] + max(0, -co) * 0.06))
        c = Vector(C["mao_parado"]) + Vector((0, -s * 0.03, 0.04))
        dB, pal, pos, dT = segura_em_pe(c, (0.02, -0.12, 0))
        d = {"Hips": (0, -0.03, 1), "Spine": (s * 0.04, -0.05, 1), "Chest": (-s * 0.06, -0.05, 1),
             "Neck": (0, -0.05, 1), "Head": (0, -0.02, 1), "Shoulder.R": (-1, 0, -0.4),
             "Shoulder.L": (1, 0, -0.4), "UpperArm.L": _n(0.18, s * 0.4, -1),
             "LowerArm.L": _n(0.1, -0.2 + s * 0.35, -1), "Hand.L": (0.05, -0.1, -1),
             "Foot.L": (0.1, -1, -0.3 + max(0, -s) * 0.4), "Foot.R": (-0.1, -1, -0.3 + max(0, s) * 0.4),
             **dB, **dT}
        d.update(pernas(pL, pR))
        return {"loc": {"Hips": (0, 0, -0.03 + abs(co) * 0.02)}, "dir": d, "palma": pal, "pos": pos,
                "curl": {"Fingers.R": -80 * cf, "Fingers.L": -25 * cf}}

    return parado, mirando, comemorando, lamentando, andando


def animacoes(arm, C):
    parado, mirando, comemorando, lamentando, andando = poses(arm, C)
    F = R.FPS
    R.animar(arm, "Parado", [(1, parado(0, 0)), (F, parado(1, 0.004)), (2 * F, parado(0, 0)),
                             (3 * F, parado(0.8, -0.004))], ciclo=True)
    R.animar(arm, "Mirando", [(1, mirando(0.0, 0)), (14, mirando(0.10, 0.5)), (28, mirando(-0.03, 1)),
                              (42, mirando(0.10, 0.5))], ciclo=True)
    R.animar(arm, "Tacada", [(1, mirando(0.0)), (16, mirando(0.15)), (21, mirando(0.16)),
                             (25, mirando(-0.14)), (36, mirando(-0.12)), (55, mirando(-0.08))])
    R.animar(arm, "Comemorando", [(1, comemorando(0, 0)), (8, comemorando(1, 1)), (15, comemorando(0, 0)),
                                  (22, comemorando(1, 1)), (30, comemorando(0, 0.2)), (45, comemorando(0, 0))])
    R.animar(arm, "Lamentando", [(1, lamentando(0)), (12, lamentando(0)), (22, lamentando(1)),
                                 (32, lamentando(-1)), (42, lamentando(0.6)), (60, lamentando(0))])
    n = 8
    R.animar(arm, "Andando", [(1 + i * 4, andando(i / n)) for i in range(n)], ciclo=True)
    arm.animation_data.action = bpy.data.actions["Parado"]


# --------------------------------------------------------------------------
# Taco do personagem e acessórios
# --------------------------------------------------------------------------

def materiais_comuns():
    L = U.mat_liso
    return {
        "taco_madeira": L("Taco_Madeira", "#d9b98a", rug=0.4),
        "taco_cabo": L("Taco_Cabo", "#3b1d12", rug=0.35),
        "taco_anel": L("Taco_Anel", "#e8e2d4", rug=0.3),
        "taco_ponteira": L("Taco_Ponteira", "#2d6cc4", rug=0.9),
        "taco_virola": L("Taco_Virola", "#f4f1ea", rug=0.3),
        "borracha": L("Taco_Borracha", "#111111", rug=0.8),
        "chapeu": L("Acess_Chapeu", "#f2efe6", rug=0.75),
        "fita": L("Acess_Fita", "#151515", rug=0.6),
        "bone": L("Acess_Bone", "#1f5fbf", rug=0.8),
        "aba": L("Acess_Aba", "#f4f4f4", rug=0.8),
        "lente": L("Acess_Lente", "#0b0d12", rug=0.08, metal=0.3),
        "armacao": L("Acess_Armacao", "#c9a440", rug=0.25, metal=1.0),
        "ouro": L("Acess_Ouro", "#e0b347", rug=0.22, metal=1.0),
        "bigode": L("Acess_Bigode", "#2a1a12", rug=0.9),
        "palito": L("Acess_Palito", "#e8d3a3", rug=0.7),
        "chinelo_sola": L("Acess_ChineloSola", "#f2f2f2", rug=0.8),
        "chinelo_tira": L("Acess_ChineloTira", "#1d9b4a", rug=0.6),
        "luva": L("Acess_Luva", "#a3171c", rug=0.35),
    }


def taco(col, MC):
    c = COMP_TACO
    perfil = [(0.0, 0.0), (0.0145, 0.0), (0.0145, 0.03), (0.014, 0.45), (0.0125, 0.47),
              (0.012, 0.75), (0.0105, c - 0.035), (0.0065, c - 0.03),
              (0.0065, c - 0.012), (0.0062, c - 0.01), (0.006, c)]
    mats = [MC["borracha"], MC["taco_cabo"], MC["taco_cabo"], MC["taco_anel"],
            MC["taco_madeira"], MC["taco_madeira"], MC["taco_madeira"], MC["taco_madeira"],
            MC["taco_virola"], MC["taco_ponteira"]]
    idx = list(dict.fromkeys(mats))
    obj = U.torneado("Taco", perfil, (0, 0, 0), idx, col, seg=14, mats=[idx.index(m) for m in mats])
    # ponteira na origem, cabo para +Y (igual ao osso "Taco" em repouso)
    obj.data.transform(Matrix.Translation((0, 0, -c)))
    obj.data.transform(Matrix.Rotation(math.radians(-90), 4, "X"))
    obj.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
    return obj


def _lathe(nome, perfil, mat, col, seg=32):
    return U.torneado(nome, perfil, (0, 0, 0), mat, col, seg=seg)


def acessorios(col, MC, A):
    """A: encaixe na cabeça do personagem: centro do topo, raio da cabeça,
    centro dos olhos, raio do olho, boca, pescoço."""
    objs = {}
    r = A["raio_cabeca"]
    # Chapéu de malandro (panamá branco com fita preta)
    ch = _lathe("Acess_ChapeuMalandro", [(0, 0), (r * 1.75, 0), (r * 1.78, 0.012), (r * 1.1, 0.02),
                                         (r * 0.98, 0.03), (r * 0.95, r * 0.55), (r * 0.7, r * 0.72),
                                         (0, r * 0.66)], MC["chapeu"], col)
    fita = U.cilindro("Acess_ChapeuFita", r * 0.985, r * 0.16, (0, 0, 0.03 + r * 0.08), MC["fita"], col, vert=32)
    ch = U.juntar([ch, fita], "Acess_ChapeuMalandro")
    ch.data.transform(Matrix.Rotation(math.radians(A.get("incl_chapeu", -8)), 4, "X"))
    ch.data.transform(Matrix.Translation(A["topo"]))
    objs["chapeu_malandro"] = ch

    # Boné com aba para frente
    bone = U.esfera("Acess_Bone", r * 1.02, (0, 0, 0), MC["bone"], col, seg=32, aneis=16, escala=(1, 1.08, 0.72))
    bm = bmesh.new(); bm.from_mesh(bone.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.002], context="VERTS")
    bm.to_mesh(bone.data); bm.free()
    aba = U.cilindro("Acess_BoneAba", r * 0.8, 0.012, (0, -r * 0.95, 0.0), MC["aba"], col, vert=32)
    aba.scale = (1, 0.75, 1)
    aba.location = (0, -r * 0.9, 0.004)
    U.aplicar_transform(aba)
    bone = U.juntar([bone, aba], "Acess_Bone")
    bone.data.transform(Matrix.Rotation(math.radians(A.get("incl_bone", 4)), 4, "X"))
    bone.data.transform(Matrix.Translation(Vector(A["topo"]) + Vector((0, -0.02, -A.get("desce_bone", 0.02)))))
    objs["bone"] = bone

    # Óculos escuros
    ro = A["raio_olho"] * 0.82
    partes = []
    for s in (1, -1):
        c = Vector(A["olho"]) * Vector((s, 1, 1)) + Vector((0, -A["raio_olho"] * 0.92, 0))
        lente = U.cilindro(f"Lente{s}", ro, 0.008, (0, 0, 0), MC["lente"], col, vert=32, rot=(math.pi / 2, 0, 0))
        lente.location = c; U.aplicar_transform(lente)
        aro = U.cilindro(f"Aro{s}", ro * 1.08, 0.006, (0, 0, 0), MC["armacao"], col, vert=32, rot=(math.pi / 2, 0, 0))
        aro.location = c + Vector((0, 0.002, 0)); U.aplicar_transform(aro)
        haste = U.caixa(f"Haste{s}", (0.006, A["haste"], 0.006), c + Vector((s * ro * 1.02, A["haste"] / 2, 0)),
                        MC["armacao"], col)
        partes += [lente, aro, haste]
    meio = Vector(A["olho"]) * Vector((0, 1, 1)) + Vector((0, -A["raio_olho"] * 0.92, ro * 0.3))
    ponte = U.caixa("Ponte", (abs(A["olho"][0]) * 2 - ro * 1.9, 0.006, 0.008), meio, MC["armacao"], col)
    objs["oculos"] = U.juntar(partes + [ponte], "Acess_Oculos")

    # Bigodão
    b = A["bigode"]
    big = []
    for s in (1, -1):
        p = U.esfera(f"Big{s}", b["tam"], (0, 0, 0), MC["bigode"], col, seg=16, aneis=8, escala=(1.6, 0.6, 0.55))
        p.location = Vector(b["pos"]) + Vector((s * b["tam"] * 1.2, 0, -b["tam"] * 0.15))
        p.rotation_euler = (0, s * math.radians(-18), 0)
        U.aplicar_transform(p)
        big.append(p)
    objs["bigode"] = U.juntar(big, "Acess_Bigode")

    # Palito no canto da boca
    pal = U.cilindro("Acess_Palito", 0.003, 0.09, (0, 0, 0), MC["palito"], col, vert=8,
                     rot=(math.radians(84), 0, math.radians(-A.get("giro_palito", 25))))
    pal.location = A["palito"]; U.aplicar_transform(pal)
    objs["palito"] = pal

    # Corrente de ouro no pescoço
    elos = []
    rc = A["raio_pescoco"]
    n = 36
    for i in range(n):
        a = i / n * 2 * math.pi
        e = U.cilindro(f"Elo{i}", 0.008, 0.005, (0, 0, 0), MC["ouro"], col, vert=8,
                       rot=(math.pi / 2 if i % 2 else 0, 0, a))
        e.location = Vector(A["pescoco"]) + Vector((math.cos(a) * rc, math.sin(a) * rc * 0.9, 0))
        e.location.z += -A.get("queda_corrente", 0.03) * max(0, -math.sin(a)) ** 1.5  # cai na frente
        U.aplicar_transform(e)
        elos.append(e)
    med = U.cilindro("Medalha", 0.02, 0.004, (0, 0, 0), MC["ouro"], col, vert=20, rot=(math.pi / 2, 0, 0))
    med.location = Vector(A["pescoco"]) + Vector((0, -rc * 0.92, -A.get("queda_corrente", 0.03) - 0.025))
    U.aplicar_transform(med)
    objs["corrente"] = U.juntar(elos + [med], "Acess_Corrente")
    return objs


def chinelos(col, MC, P):
    """P: lista de (centro_do_pe, comprimento, largura, osso)."""
    objs = []
    for nome, c, comp, larg, osso in P:
        sola = U.caixa(f"Sola_{nome}", (larg, comp, 0.014), Vector(c) + Vector((0, 0, -0.004)),
                       MC["chinelo_sola"], col, chanfro=0.005)
        tiras = []
        frente = Vector(c) + Vector((0, -comp * 0.22, 0.008))
        for sgn in (1, -1):
            lado_p = Vector(c) + Vector((sgn * larg * 0.46, comp * 0.02, 0.008))
            meio = (frente + lado_p) / 2 + Vector((0, 0, larg * 0.28))
            for a, b_ in ((frente, meio), (meio, lado_p)):
                v = b_ - a
                t = U.caixa(f"Tira{sgn}", (0.012, v.length + 0.01, 0.006), (0, 0, 0), MC["chinelo_tira"], col)
                t.rotation_euler = Vector((0, 1, 0)).rotation_difference(v.normalized()).to_euler()
                t.location = (a + b_) / 2
                U.aplicar_transform(t)
                tiras.append(t)
        o = U.juntar([sola] + tiras, f"Acess_Chinelo_{nome}")
        objs.append((o, osso))
    return objs


# --------------------------------------------------------------------------
# SAPO
# --------------------------------------------------------------------------

S_SAPO = 1.25  # o modelo vem com 1,28 m; fica com ~1,60 m

SAPO_J = {k: Vector(v) * S_SAPO for k, v in {
    "quadril": (0, 0.0, 0.50), "coluna": (0, 0.0, 0.62), "peito": (0, 0.0, 0.78),
    "pescoco": (0, 0.0, 0.94), "cabeca": (0, -0.01, 1.02), "topo": (0, -0.01, 1.25),
    "clavicula": (0.03, 0, 0.88), "ombro": (0.135, 0, 0.82), "cotovelo": (0.32, 0, 0.82),
    "pulso": (0.50, 0, 0.815), "base_dedos": (0.565, 0, 0.815), "dedos": (0.66, 0, 0.815),
    "coxa": (0.072, 0, 0.48), "joelho": (0.072, -0.005, 0.28), "tornozelo": (0.075, 0, 0.085),
    "ponta_pe": (0.09, -0.17, 0.02),
}.items()}

SAPO_POSTURA = {
    "ponta_mira": (-0.12, -0.90, CENTRO_BOLA), "elev_taco": 4,
    "dist_ponte": 0.22, "dist_pegada": 0.95,
    "mao_ponte_dir": (-0.2, -1, -0.22), "ponte_a": 0.07, "ponte_desloc": (0.03, 0.0, -0.03),
    "mao_a": 0.09, "mao_lat": 0.022,
    "incl": (0.45, 0.8, 0.95, 0.6, 0.15),
    "quadril_mira": (0.03, 0.02, -0.05),
    "pe_mira_L": (0.17, -0.17, 0.106), "pe_mira_R": (-0.16, 0.20, 0.106),
    "largura_pes": 0.10, "tornozelo": 0.106, "passo": 0.15,
    "mao_parado": (-0.24, -0.16, 0.78),
    "punho_alto": (-0.33, -0.06, 1.52),
    "rosto": (0.0, -0.23, 1.49),
}

SAPO_ACESS = {
    "topo": (0, 0.05, 1.49), "raio_cabeca": 0.15, "incl_chapeu": -6, "incl_bone": 6, "desce_bone": -0.02,
    "olho": (0.16, -0.08, 1.515), "raio_olho": 0.095, "haste": 0.12,
    "bigode": {"pos": (0, -0.405, 1.37), "tam": 0.05},
    "palito": (0.19, -0.2, 1.345), "giro_palito": 35,
    "pescoco": (0, 0.0, 1.17), "raio_pescoco": 0.14, "queda_corrente": 0.07, "osso_corrente": "Chest",
}


def construir_sapo():
    limpar_cena()
    col = bpy.context.scene.collection
    malhas = importar(os.path.join(ORIGINAIS, "sapo.glb"))
    escalar(malhas, S_SAPO)
    nomes = {"Group2SG": "Sapo_Calca", "blinn3SG": "Sapo_Pele_Cabeca", "blinn2SG": "Sapo_Pele_Maos",
             "blinn1SG": "Sapo_Pele_Pes", "blinn4SG": "Sapo_Boca", "prefix_ojosSG": "Sapo_Olhos",
             "chompaSG": "Sapo_Blusa"}
    for m in bpy.data.materials:
        if m.name in nomes:
            m.name = nomes[m.name]
    reduzir_imagens(1024)
    cores = {"Sapo_Blusa": tingivel(bpy.data.materials["Sapo_Blusa"], 0.75),
             "Sapo_Calca": tingivel(bpy.data.materials["Sapo_Calca"], 0.75)}
    corpo = U.juntar(malhas, "Sapo_Corpo")
    # remove pele escondida debaixo da roupa (evita "furos" quando o corpo dobra)
    mats_ = [m.name for m in corpo.data.materials]
    bm = bmesh.new(); bm.from_mesh(corpo.data)
    tirar = []
    for f in bm.faces:
        nome_m = mats_[f.material_index]
        c = f.calc_center_median()
        if nome_m == "Sapo_Pele_Maos" and abs(c.x) < 0.42 * S_SAPO:
            tirar.append(f)
        elif nome_m == "Sapo_Pele_Pes" and c.z > 0.16 * S_SAPO:
            tirar.append(f)
    bmesh.ops.delete(bm, geom=tirar, context="FACES")
    bm.to_mesh(corpo.data); bm.free()
    print("pele escondida removida:", len(tirar), "faces")
    arm = esqueleto_humano("Sapo", SAPO_J, col)
    mats = [m.name for m in corpo.data.materials]
    rigidos = {mats.index(n): "Head" for n in ("Sapo_Pele_Cabeca", "Sapo_Olhos", "Sapo_Boca")}
    pesar(corpo, arm, rigidos=rigidos, excluir=("Taco",))
    return col, arm, corpo, cores


# --------------------------------------------------------------------------
# PINGUIM
# --------------------------------------------------------------------------

S_PING = 1.70 / 6.05          # o modelo vem com ~6 unidades de altura
Z_PING = 2.42                 # sola do pé no modelo original


def po(x, y, z):
    """Converte um ponto do modelo original do pinguim para metros na cena."""
    return Vector((x * S_PING, y * S_PING, (z + Z_PING) * S_PING))


PALETA_PING = {
    "Pinguim_Corpo": ((0.12, 0.12, 0.12), "#5d6169"),
    "Pinguim_Barriga": ((1.0, 1.0, 1.0), "#f3f1ea"),
    "Pinguim_Pes": ((0.82, 0.59, 0.67), "#f0a8b8"),
    "Pinguim_Bico": ((0.9, 0.42, 0.1), "#f08a24"),
    "Pinguim_Olhos": ((0.05, 0.05, 0.05), "#0b0b0d"),
}


def _ilhas_faces(bm):
    vis = {}
    ilhas = []
    for f in bm.faces:
        if f in vis:
            continue
        k = len(ilhas); pilha = [f]; lista = []
        while pilha:
            a = pilha.pop()
            if a in vis:
                continue
            vis[a] = k; lista.append(a)
            for e in a.edges:
                pilha.extend(e.link_faces)
        ilhas.append(lista)
    return ilhas


def construir_pinguim():
    limpar_cena()
    col = bpy.context.scene.collection
    malhas = importar(os.path.join(ORIGINAIS, "pinguim_ladrao.glb"))
    mats = {}
    for nome_m, (_, hexa) in PALETA_PING.items():
        mats[nome_m] = U.mat_liso(nome_m, hexa, rug=0.08 if "Olhos" in nome_m else 0.55)
    ordem_m = list(PALETA_PING)
    for o in malhas:
        me = o.data
        cl = np.array([c.color[:3] for c in me.color_attributes["Color"].data])  # cores lineares por canto
        cor_face = np.array([cl[list(p.loop_indices)].mean(0) for p in me.polygons])
        bm = bmesh.new(); bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        ilhas = _ilhas_faces(bm)
        apagar = []
        partes = {"bracoL": [], "bracoR": [], "pernaL": [], "pernaR": []}
        for ilha in ilhas:
            cores = cor_face[[f.index for f in ilha]]
            cm = cores.mean(0)
            P = np.array([f.calc_center_median()[:] for f in ilha])
            mn, mx = P.min(0), P.max(0)
            arma = mn[0] > 0.44 and mx[0] < 0.9 and mn[1] > -3.9 and mx[1] < -1.08 and mn[2] > 0.15 and mx[2] < 1.6
            saco = np.linalg.norm(cm - np.array([0.68, 0.5, 0.34])) < 0.13
            if arma or saco:
                apagar.extend(ilha)
                continue
            olhos = mn[2] > 2.9 and cm.mean() < 0.09
            for f, c in zip(ilha, cores):
                if olhos:
                    nome_m = "Pinguim_Olhos"
                else:
                    nome_m = min(ordem_m[:4], key=lambda n: np.linalg.norm(c - np.array(PALETA_PING[n][0])))
                    if nome_m == "Pinguim_Barriga" and f.calc_center_median().y > -0.3:
                        nome_m = "Pinguim_Corpo"  # mancha branca nas costas
                f.material_index = ordem_m.index(nome_m)
            corpo_cor = np.linalg.norm(cm - np.array(PALETA_PING["Pinguim_Corpo"][0])) < 0.1
            pe_cor = np.linalg.norm(cm - np.array(PALETA_PING["Pinguim_Pes"][0])) < 0.15
            if corpo_cor and mn[0] > 0.5 and mn[1] < -1.5:
                partes["bracoL"].extend(ilha)
            elif corpo_cor and mx[0] < -0.6:
                partes["bracoR"].extend(ilha)
            elif pe_cor:
                partes["pernaL" if P[:, 0].mean() > 0 else "pernaR"].extend(ilha)
        membros = {v for faces in partes.values() for f in faces for v in f.verts}
        bmesh.ops.delete(bm, geom=list(set(apagar)), context="FACES")
        # solda as emendas entre retalhos do tronco (sem grudar nadadeiras e pernas)
        bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v.is_valid and v not in membros], dist=0.004)
        me.materials.clear()
        for n in ordem_m:
            me.materials.append(mats[n])
        bm.to_mesh(me); bm.free()
        for a in list(me.color_attributes):
            me.color_attributes.remove(a)
        print(o.name, "apagadas", len(set(apagar)), "faces; partes", {k: len(v) for k, v in partes.items()})
        o["partes"] = 1
    # partes por região espacial (robusto depois de apagar/decimar)
    corpo = U.juntar(malhas, "Pinguim_Corpo")
    dec = corpo.modifiers.new("Reduzir", "DECIMATE")
    dec.ratio = 0.42
    U.aplicar_modificadores(corpo)
    escalar([corpo], S_PING, (0, 0, Z_PING * S_PING))
    espelhar_nadadeira(corpo)
    U.suavizar(corpo, True, 50)
    return col, corpo


def espelhar_nadadeira(corpo):
    """A nadadeira direita vem enrolada (segurava o saco). Troca por uma cópia
    espelhada da esquerda, que é reta, para as duas animarem igual."""
    bm = bmesh.new(); bm.from_mesh(corpo.data)
    ilhas = _ilhas_faces(bm)
    L = R_ = None
    for ilha in ilhas:
        P = np.array([f.calc_center_median()[:] for f in ilha])
        mn, mx = P.min(0), P.max(0)
        if len(ilha) < 300:
            continue
        if mn[0] > po(0.5, 0, 0).x and mn[1] < po(0, -1.5, 0).y:
            L = ilha
        elif mx[0] < po(-0.6, 0, 0).x:
            R_ = ilha
    if L and R_:
        vs_R = list({v for f in R_ for v in f.verts})
        bmesh.ops.delete(bm, geom=vs_R, context="VERTS")
        # fecha furos que ficaram no corpo (onde a nadadeira antiga encostava)
        borda = {e for e in bm.edges if e.is_boundary}
        laços = []
        while borda:
            e0 = borda.pop(); laço = [e0]; pilha = [e0]
            while pilha:
                e = pilha.pop()
                for v in e.verts:
                    for e2 in v.link_edges:
                        if e2 in borda:
                            borda.discard(e2); laço.append(e2); pilha.append(e2)
            laços.append(laço)
        n = 0
        for laço in laços:
            c = sum((v.co for e in laço for v in e.verts), Vector()) / (2 * len(laço))
            if c.x < -0.08 and c.y > -0.12 and 0.75 < c.z < 1.25 and len(laço) > 8:
                bmesh.ops.holes_fill(bm, edges=laço, sides=0)
                n += 1
                print("furo fechado em", tuple(round(x, 2) for x in c), len(laço), "arestas")
        geom = list({v for f in L for v in f.verts}) + list({e for f in L for e in f.edges}) + L
        novo = bmesh.ops.duplicate(bm, geom=geom)["geom"]
        for el in novo:
            if isinstance(el, bmesh.types.BMVert):
                el.co.x = -el.co.x
        bmesh.ops.reverse_faces(bm, faces=[el for el in novo if isinstance(el, bmesh.types.BMFace)])
        print("nadadeira direita espelhada")
    bm.to_mesh(corpo.data); bm.free()


def regioes_pinguim(corpo):
    """Separa nadadeiras e pernas por ilhas e posição (depois de decimar)."""
    me = corpo.data
    bm = bmesh.new(); bm.from_mesh(me)
    ilhas = _ilhas_faces(bm)
    grupos = {k: corpo.vertex_groups.new(name=k) for k in ("bracoL", "bracoR", "pernaL", "pernaR", "tronco")}
    info = {}
    mats_ = [m.name for m in me.materials]
    for ilha in ilhas:
        P = np.array([f.calc_center_median()[:] for f in ilha])
        mn, mx = P.min(0), P.max(0)
        mat = mats_[np.bincount([f.material_index for f in ilha]).argmax()]
        vs = sorted({v.index for f in ilha for v in f.verts})
        if mat == "Pinguim_Corpo" and mn[0] > po(0.5, 0, 0).x and mn[1] < po(0, -1.5, 0).y:
            k = "bracoL"
        elif mat == "Pinguim_Corpo" and mx[0] < -po(0.5, 0, 0).x and mn[1] < po(0, -1.5, 0).y:
            k = "bracoR"
        elif mat == "Pinguim_Pes":
            k = "pernaL" if P[:, 0].mean() > 0 else "pernaR"
        else:
            k = "tronco"
        grupos[k].add(vs, 1.0, "REPLACE")
        info.setdefault(k, []).extend(vs)
        if len(ilha) > 200:
            print("ILHA", k, mat, len(ilha), np.round(mn, 2), np.round(mx, 2))
    bm.free()
    V = np.array([v.co[:] for v in me.vertices])
    return {k: V[sorted(set(v))] for k, v in info.items()}


def eixo_nadadeira(P):
    """Raiz e ponta da nadadeira pelo eixo principal (PCA)."""
    c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c)
    e = vt[0]
    t = (P - c) @ e
    a, b = c + e * t.min(), c + e * t.max()
    # raiz = extremo mais perto do eixo do corpo
    if np.hypot(a[0], a[1]) > np.hypot(b[0], b[1]):
        a, b = b, a
    return Vector(a), Vector(b)


def montar(nome, col, arm, corpo, acess_med, pes, cores, MC):
    tc = taco(col, MC)
    tc.data.transform(Matrix.Translation(TACO_REPOUSO))
    prender(tc, arm, "Taco")
    acess = acessorios(col, MC, acess_med)
    for chave_, o in acess.items():
        prender(o, arm, acess_med.get("osso_corrente", "Chest") if chave_ == "corrente" else "Head")
    for o, osso in chinelos(col, MC, pes):
        prender(o, arm, osso)
    # cores padrão viram "extras" no glTF (o jogo lê para saber a cor original)
    arm["cores_padrao"] = {k: [round(float(x), 4) for x in v] for k, v in cores.items() if v is not None}
    return tc


def exportar(nome, arm):
    os.makedirs(SAIDA, exist_ok=True)
    caminho = os.path.join(SAIDA, f"{nome}.glb")
    for o in bpy.context.view_layer.objects:
        o.select_set(o == arm or o.parent == arm)
    bpy.ops.export_scene.gltf(
        filepath=caminho, export_format="GLB", use_selection=True,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_frame_step=1, export_optimize_animation_size=True, export_extras=True,
        export_image_format="WEBP", export_image_quality=82, export_apply=False,
        export_yup=True, export_skins=True, export_def_bones=False,
    )
    print("EXPORTADO", nome, f"{os.path.getsize(caminho) / 1e6:.1f} MB")


def render_poses(nome, arm, acoes, quadros=None):
    """Folha de conferência: cada animação vista de lado e de frente."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 560; sc.render.resolution_y = 600
    for o in bpy.data.objects:
        if o.name.startswith("Acess_") and "Chinelo" not in o.name:
            o.hide_render = True
    w = bpy.data.worlds.new("W"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.58, 0.62, 1)
    sol = bpy.data.lights.new("Sol", "SUN"); sol.energy = 3.5
    so = bpy.data.objects.new("Sol", sol); so.rotation_euler = (0.7, 0.2, 0.5); sc.collection.objects.link(so)
    # mesa de referência (caixa na altura do pano)
    mesa = U.caixa("RefMesa", (0.9, 0.9, 0.06), (0, -1.25, ALTURA_MESA - 0.03), U.mat_liso("Ref", "#1c6b3a"), sc.collection)
    bola = U.esfera("RefBola", 0.027, (SAPO_POSTURA["ponta_mira"][0], SAPO_POSTURA["ponta_mira"][1] - 0.03, CENTRO_BOLA),
                    U.mat_liso("RefB", "#f5f5f5"), sc.collection)
    arquivos = []
    for acao, q in acoes:
        arm.animation_data.action = bpy.data.actions[acao]
        sc.frame_set(q)
        for vista, pos in (("lado", (3.2, -0.45, 1.0)), ("frente", (0.9, -3.3, 1.1)), ("tras", (-2.2, 2.4, 1.6))):
            cd = bpy.data.cameras.new(vista); cd.type = "ORTHO"; cd.ortho_scale = 2.0
            cam = bpy.data.objects.new(vista, cd); sc.collection.objects.link(cam)
            cam.location = pos
            alvo = Vector((0, -0.45, 0.85))
            cam.rotation_euler = (alvo - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
            sc.camera = cam
            f = os.path.join(RENDERS, f"_tmp_{nome}_{acao}_{q}_{vista}.png")
            sc.render.filepath = f
            bpy.ops.render.render(write_still=True)
            arquivos.append(f)
    bpy.data.objects.remove(mesa); bpy.data.objects.remove(bola)
    for o in bpy.data.objects:
        o.hide_render = False
    return arquivos


def render_acessorios(nome, arm, centro_cabeca):
    sc = bpy.context.scene
    sc.render.resolution_x = 420; sc.render.resolution_y = 420
    arm.animation_data.action = bpy.data.actions["Parado"]
    sc.frame_set(1)
    acess = [o for o in bpy.data.objects if o.name.startswith("Acess_") and "Chinelo" not in o.name]
    grupos = {}
    for o in acess:
        grupos.setdefault(o.name.split(".")[0], []).append(o)
    arquivos = []
    for chave_ in list(grupos) + ["nenhum"]:
        for o in acess:
            o.hide_render = o.name.split(".")[0] != chave_
        for vista, d in (("34", Vector((0.55, -1, 0.15))), ("lado", Vector((1, -0.05, 0.05)))):
            cd = bpy.data.cameras.new("c"); cd.type = "ORTHO"; cd.ortho_scale = 0.75
            cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam)
            c = Vector(centro_cabeca)
            cam.location = c + d.normalized() * 3
            cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
            sc.camera = cam
            f = os.path.join(RENDERS, f"_tmp_{nome}_acess_{chave_}_{vista}.png")
            sc.render.filepath = f
            bpy.ops.render.render(write_still=True)
            arquivos.append(f)
    for o in acess:
        o.hide_render = False
    return arquivos


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    quais = args or ["sapo"]
    if "sapo" in quais:
        col, arm, corpo, cores = construir_sapo()
        MC = materiais_comuns()
        pes = [("L", Vector((0.098, -0.10, 0.0)) * S_SAPO * Vector((1, 1, 0)), 0.30, 0.15, "Foot.L"),
               ("R", Vector((-0.098, -0.10, 0.0)) * S_SAPO * Vector((1, 1, 0)), 0.30, 0.15, "Foot.R")]
        montar("sapo", col, arm, corpo, SAPO_ACESS, pes, cores, MC)
        animacoes(arm, SAPO_POSTURA)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(U.RAIZ, "blender", "personagem_sapo.blend"))
        exportar("sapo", arm)
        if os.environ.get("RENDER", "1") != "0":
            fs = render_poses("sapo", arm, [("Parado", 1), ("Mirando", 1), ("Tacada", 22),
                                            ("Comemorando", 8), ("Lamentando", 22), ("Andando", 9)])
            print("RENDERS", " ".join(fs))
            if os.environ.get("ACESS", "0") == "1":
                render_acessorios("sapo", arm, (0, -0.15, 1.45))
    if "pinguim" in quais:
        col, corpo, arm = preparar_pinguim()
        MC = materiais_comuns()
        if os.environ.get("SO_REPOUSO") == "1":
            render_repouso("pinguim", arm)
        else:
            pes = [("L", PING_PES["L"], 0.30, 0.22, "Foot.L"), ("R", PING_PES["R"], 0.30, 0.22, "Foot.R")]
            montar("pinguim", col, arm, corpo, PING_ACESS, pes,
                   {}, MC)
            animacoes(arm, PING_POSTURA)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(U.RAIZ, "blender", "personagem_pinguim.blend"))
            exportar("pinguim", arm)
            if os.environ.get("RENDER", "1") != "0":
                render_poses("pinguim", arm, [("Parado", 1), ("Mirando", 1), ("Tacada", 22),
                                              ("Comemorando", 8), ("Lamentando", 22), ("Andando", 9)])
                if os.environ.get("ACESS", "0") == "1":
                    render_acessorios("pinguim", arm, PING_ACESS["topo"] + Vector((0, -0.05, -0.12)))
    print("FIM OK")


PING_PES = {}
PING_ACESS = {
    "topo": Vector((0, 0.005, 1.628)), "raio_cabeca": 0.095, "incl_chapeu": -6, "incl_bone": 6, "desce_bone": 0.0,
    "olho": (0.03, -0.07, 1.545), "raio_olho": 0.034, "haste": 0.09,
    "bigode": {"pos": (0, -0.118, 1.335), "tam": 0.03},
    "palito": (0.035, -0.19, 1.36), "giro_palito": 25,
    "pescoco": (0, 0.005, 1.17), "raio_pescoco": 0.13, "queda_corrente": 0.04, "osso_corrente": "Chest",
}
PING_POSTURA = {
    "ponta_mira": (-0.36, -0.80, CENTRO_BOLA), "elev_taco": 5,
    "dist_ponte": 0.22, "dist_pegada": 1.10,
    "mao_ponte_dir": (-0.3, -1, -0.15), "ponte_a": 0.05, "ponte_desloc": (0.04, 0.03, -0.02),
    "mao_pegada_dir": (-0.3, 1, -0.3), "palma_pegada": (1, 0, 0),
    "mao_a": 0.05, "mao_lat": 0.03, "curl_fator": 0.35,
    "incl": (0.12, 0.18, 0.25, 0.15, 0.05),
    "giro_mira": -65, "giro_cabeca": 60,
    "quadril_mira": (0.0, 0.0, -0.02),
    "pe_mira_L": (0.08, -0.16, 0.061), "pe_mira_R": (-0.08, 0.16, 0.061),
    "pe_dir_mira": ((-0.7, -0.7, -0.2), (-1, -0.2, -0.2)),
    "largura_pes": 0.156, "y_pes": -0.07, "tornozelo": 0.061, "passo": 0.10,
    "mao_parado": (-0.37, -0.20, 0.64),
    "punho_alto": (-0.40, -0.05, 1.18),
    "rosto": (0.0, -0.15, 1.40),
}


def preparar_pinguim():
    col, corpo = construir_pinguim()
    reg = regioes_pinguim(corpo)
    raizL, pontaL = eixo_nadadeira(reg["bracoL"])
    raizR, pontaR = eixo_nadadeira(reg["bracoR"])
    J = {"quadril": po(0, 0, -0.7), "coluna": po(0, 0, 0.2), "peito": po(0, 0, 1.1),
         "pescoco": po(0, 0, 1.95), "cabeca": po(0, -0.05, 2.25), "topo": po(0, -0.05, 3.6)}
    for lado, raiz, ponta in (("L", raizL, pontaL), ("R", raizR, pontaR)):
        J[f"clavicula.{lado}"] = Vector((raiz.x * 0.3, raiz.y * 0.5, raiz.z + 0.02))
        J[f"ombro.{lado}"] = raiz
        J[f"cotovelo.{lado}"] = raiz.lerp(ponta, 0.42)
        J[f"pulso.{lado}"] = raiz.lerp(ponta, 0.80)
        J[f"base_dedos.{lado}"] = raiz.lerp(ponta, 0.90)
        J[f"dedos.{lado}"] = ponta
        P = reg[f"perna{lado}"]
        zmin, zmax = P[:, 2].min(), P[:, 2].max()
        topo = P[P[:, 2] > zmax - 0.03]
        base = P[P[:, 2] < zmin + 0.05]
        J[f"coxa.{lado}"] = Vector((topo[:, 0].mean(), topo[:, 1].mean(), zmax - 0.02))
        J[f"tornozelo.{lado}"] = Vector((base[:, 0].mean() * 0.9, base[:, 1].mean() + 0.03, zmin + 0.06))
        J[f"joelho.{lado}"] = J[f"coxa.{lado}"].lerp(J[f"tornozelo.{lado}"], 0.5) + Vector((0, -0.02, 0))
        J[f"ponta_pe.{lado}"] = Vector((base[:, 0].mean(), base[:, 1].min() + 0.02, zmin + 0.01))
        PING_PES[lado] = Vector((base[:, 0].mean(), base[:, 1].mean(), 0.0))
    for k in sorted(J):
        print("J", k, tuple(round(x, 3) for x in J[k]))
    arm = esqueleto_humano("Pinguim", J, col)
    mats_ = [m.name for m in corpo.data.materials]
    rigidos = {mats_.index(n): "Head" for n in ("Pinguim_Olhos", "Pinguim_Bico")}
    lados = {}
    for lado in ("L", "R"):
        lados[f"braco{lado}"] = [f"{b}.{lado}" for b in ("Shoulder", "UpperArm", "LowerArm", "Hand", "Fingers")]
        lados[f"perna{lado}"] = [f"{b}.{lado}" for b in ("Thigh", "Shin", "Foot")]
    lados["tronco"] = ["Hips", "Spine", "Chest", "Neck", "Head"]
    pesar(corpo, arm, rigidos=rigidos, excluir=("Taco",), regioes=lados)
    return col, corpo, arm


def render_repouso(nome, arm):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 700; sc.render.resolution_y = 700
    w = bpy.data.worlds.new("W"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.58, 0.62, 1)
    sol = bpy.data.lights.new("Sol", "SUN"); sol.energy = 3.5
    so = bpy.data.objects.new("Sol", sol); so.rotation_euler = (0.7, 0.2, 0.5); sc.collection.objects.link(so)
    arm.show_in_front = True
    for vista, pos in (("lado", (3.2, 0, 0.9)), ("frente", (0.4, -3.3, 1.0)), ("cima", (0.01, 0, 4)), ("tras", (-2.4, 2.4, 1.4))):
        cd = bpy.data.cameras.new(vista); cd.type = "ORTHO"; cd.ortho_scale = 2.0
        cam = bpy.data.objects.new(vista, cd); sc.collection.objects.link(cam)
        cam.location = pos
        alvo = Vector((0, -0.1, 0.85))
        cam.rotation_euler = (alvo - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
        sc.render.filepath = os.path.join(RENDERS, f"_tmp_{nome}_repouso_{vista}.png")
        bpy.ops.render.render(write_still=True)


main()
