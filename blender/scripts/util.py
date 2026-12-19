"""Funções de apoio para montar o boteco no Blender (bpy)."""

import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX_PH = os.path.join(RAIZ, "blender", "texturas", "polyhaven")
TEX_GERADAS = os.path.join(RAIZ, "blender", "texturas", "geradas")

rng = random.Random(51)  # semente fixa: o bar sai sempre igual


# --- Coleções ---------------------------------------------------------------
def colecao(nome, pai=None):
    col = bpy.data.collections.get(nome) or bpy.data.collections.new(nome)
    destino = pai or bpy.context.scene.collection
    if col.name not in destino.children:
        destino.children.link(col)
    return col


def mover_para(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


# --- Cores ------------------------------------------------------------------
def lin(c):
    """sRGB (0–1) → linear."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_cor(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def cor_lin(c):
    if isinstance(c, str):
        c = hex_cor(c)
    return (lin(c[0]), lin(c[1]), lin(c[2]), 1.0)


# --- Materiais --------------------------------------------------------------
def _bsdf(mat):
    return mat.node_tree.nodes.get("Principled BSDF")


def mat_liso(nome, cor, rug=0.6, metal=0.0, emissao=0.0, alfa=1.0, transmissao=0.0):
    mat = bpy.data.materials.get(nome)
    if mat:
        return mat
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    b = _bsdf(mat)
    c = cor_lin(cor)
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rug
    b.inputs["Metallic"].default_value = metal
    if emissao > 0:
        b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = emissao
    if alfa < 1.0:
        b.inputs["Alpha"].default_value = alfa
        mat.surface_render_method = "BLENDED"
    if transmissao > 0:
        b.inputs["Transmission Weight"].default_value = transmissao
    mat.diffuse_color = c
    return mat


def _imagem(caminho, nao_cor=False):
    img = bpy.data.images.load(caminho, check_existing=True)
    if nao_cor:
        img.colorspace_settings.name = "Non-Color"
    return img


def mat_pbr(nome, pasta, tinta=None, rug=None, usar_cor=True, normal_forca=1.0,
            metal=0.0):
    """Material com texturas do Poly Haven.
    tinta: cor multiplicada sobre a textura (vira baseColorFactor no glTF).
    usar_cor=False: usa só relevo/rugosidade da textura e a cor lisa `tinta`."""
    mat = bpy.data.materials.get(nome)
    if mat:
        return mat
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    nt = mat.node_tree
    b = _bsdf(mat)
    base = os.path.join(TEX_PH, pasta)
    b.inputs["Metallic"].default_value = metal

    if usar_cor:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = _imagem(os.path.join(base, "Diffuse.jpg"))
        tex.location = (-700, 300)
        if tinta:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.location = (-300, 300)
            nt.links.new(tex.outputs["Color"], mix.inputs[6])
            mix.inputs[7].default_value = cor_lin(tinta)
            nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = cor_lin(tinta or (0.5, 0.5, 0.5))

    if rug is None:
        rt = nt.nodes.new("ShaderNodeTexImage")
        rt.image = _imagem(os.path.join(base, "Rough.jpg"), nao_cor=True)
        rt.location = (-700, 0)
        nt.links.new(rt.outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rug

    nt_tex = nt.nodes.new("ShaderNodeTexImage")
    nt_tex.image = _imagem(os.path.join(base, "nor_gl.jpg"), nao_cor=True)
    nt_tex.location = (-700, -300)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = normal_forca
    nmap.location = (-300, -300)
    nt.links.new(nt_tex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    mat.diffuse_color = cor_lin(tinta) if tinta else (0.6, 0.6, 0.6, 1)
    return mat


def mat_imagem(nome, caminho, rug=0.5, emissao=0.0):
    """Material com uma imagem gerada (rótulo, placa, azulejo)."""
    mat = bpy.data.materials.get(nome)
    if mat:
        return mat
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    nt = mat.node_tree
    b = _bsdf(mat)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _imagem(caminho)
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rug
    if emissao > 0:
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emissao
    return mat


# --- UV em escala de mundo --------------------------------------------------
def uv_mundo(obj, escala=1.0, giro=0.0, desloc=(0.0, 0.0)):
    """Projeção em caixa: a textura repete a cada `escala` metros,
    independente do tamanho do objeto (o rejunte do piso fica do tamanho certo)."""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    mw = obj.matrix_basis
    c, s = math.cos(giro), math.sin(giro)
    for poly in me.polygons:
        n = (mw.to_3x3() @ poly.normal)
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = mw @ me.vertices[me.loops[li].vertex_index].co
            if ax == 2:
                u, v = co.x, co.y
            elif ax == 0:
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            u, v = u * c - v * s, u * s + v * c
            uv[li].uv = (u / escala + desloc[0], v / escala + desloc[1])


# --- Primitivas -------------------------------------------------------------
def _novo(nome, me, col, mat=None):
    obj = bpy.data.objects.new(nome, me)
    col.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj


def caixa(nome, tam, pos, mat, col, rot=(0, 0, 0), chanfro=0.0, seg=2, uv=None):
    """Caixa de tamanho total `tam`, centrada em `pos`. `chanfro` arredonda as quinas."""
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(tam), verts=bm.verts)
    if chanfro > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=chanfro,
                        segments=seg, profile=0.5, affect="EDGES")
    bm.to_mesh(me)
    bm.free()
    obj = _novo(nome, me, col, mat)
    obj.rotation_euler = rot
    obj.location = pos
    suavizar(obj, chanfro > 0)
    if uv:
        aplicar_transform(obj)
        uv_mundo(obj, uv)
    return obj


def cilindro(nome, raio, altura, pos, mat, col, vert=24, rot=(0, 0, 0), raio2=None,
             tampa=True, chanfro=0.0):
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=tampa, cap_tris=False, segments=vert,
                          radius1=raio, radius2=raio if raio2 is None else raio2,
                          depth=altura)
    if chanfro > 0:
        ares = [e for e in bm.edges if len(e.link_faces) == 2 and
                abs(e.link_faces[0].normal.angle(e.link_faces[1].normal)) > 0.8]
        bmesh.ops.bevel(bm, geom=ares, offset=chanfro, segments=2, affect="EDGES")
    bm.to_mesh(me)
    bm.free()
    obj = _novo(nome, me, col, mat)
    obj.location = pos
    obj.rotation_euler = rot
    suavizar(obj, True)
    return obj


def esfera(nome, raio, pos, mat, col, seg=24, aneis=12, escala=(1, 1, 1)):
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=aneis, radius=raio)
    bmesh.ops.scale(bm, vec=Vector(escala), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    obj = _novo(nome, me, col, mat)
    obj.location = pos
    suavizar(obj, True)
    return obj


def torneado(nome, perfil, pos, mat, col, seg=20, mats=None):
    """Sólido de revolução: `perfil` = lista de (raio, z) de baixo para cima.
    `mats` = lista de índices de material por faixa (opcional)."""
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    aneis = []
    for r, z in perfil:
        anel = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            anel.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        aneis.append(anel)
    for k in range(len(aneis) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((aneis[k][i], aneis[k][j], aneis[k + 1][j], aneis[k + 1][i]))
            if mats:
                f.material_index = mats[k]
    # tampas
    if perfil[0][0] > 1e-4:
        f = bm.faces.new(list(reversed(aneis[0])))
        if mats:
            f.material_index = mats[0]
    if perfil[-1][0] > 1e-4:
        f = bm.faces.new(aneis[-1])
        if mats:
            f.material_index = mats[-1]
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    obj = _novo(nome, me, col)
    if isinstance(mat, (list, tuple)):
        for m in mat:
            obj.data.materials.append(m)
    else:
        obj.data.materials.append(mat)
    obj.location = pos
    suavizar(obj, True)
    return obj


def texto(nome, conteudo, tam, pos, mat, col, rot=(math.pi / 2, 0, 0), espessura=0.002,
          alinhar="CENTER"):
    curva = bpy.data.curves.new(nome, "FONT")
    curva.body = conteudo
    curva.size = tam
    curva.extrude = espessura
    curva.align_x = alinhar
    curva.align_y = "CENTER"
    obj = bpy.data.objects.new(nome, curva)
    col.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    # converte para malha (o glTF não exporta texto)
    return para_malha(obj)


# --- Operações --------------------------------------------------------------
def suavizar(obj, liso=True, angulo=35):
    if obj.type != "MESH":
        return
    for p in obj.data.polygons:
        p.use_smooth = liso
    if liso:
        obj.data.set_sharp_from_angle(angle=math.radians(angulo))


def aplicar_transform(obj):
    me = obj.data
    me.transform(obj.matrix_basis)
    obj.matrix_basis = Matrix.Identity(4)


def _malha_avaliada(obj):
    """Malha final do objeto (com modificadores aplicados), sem usar bpy.ops."""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = obj.evaluated_get(dg)
    return bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)


def aplicar_modificadores(obj):
    if not obj.modifiers:
        return obj
    novo = _malha_avaliada(obj)
    obj.modifiers.clear()
    velho = obj.data
    obj.data = novo
    if velho.users == 0:
        bpy.data.meshes.remove(velho)
    return obj


def furar(alvo, cortador, apagar=True):
    """Subtrai `cortador` de `alvo` (booleana exata)."""
    mod = alvo.modifiers.new("Furo", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cortador
    aplicar_modificadores(alvo)
    if apagar:
        bpy.data.objects.remove(cortador, do_unlink=True)


def para_malha(obj):
    """Converte texto/curva em objeto de malha."""
    me = _malha_avaliada(obj)
    novo = bpy.data.objects.new(obj.name, me)
    for c in obj.users_collection:
        c.objects.link(novo)
    novo.matrix_basis = obj.matrix_basis.copy()
    bpy.data.objects.remove(obj, do_unlink=True)
    return novo


def juntar(objs, nome):
    """Une vários objetos num só (menos objetos = jogo mais leve)."""
    objs = [o for o in objs if o and o.type == "MESH"]
    if not objs:
        return None
    col = objs[0].users_collection[0]
    mats = []
    bm = bmesh.new()
    for o in objs:
        aplicar_modificadores(o)
        tmp = o.data.copy()
        tmp.transform(o.matrix_basis)
        if not tmp.uv_layers:
            tmp.uv_layers.new(name="UVMap")
        else:
            tmp.uv_layers[0].name = "UVMap"
        mapa = []
        for m in tmp.materials:
            if m not in mats:
                mats.append(m)
            mapa.append(mats.index(m))
        for p in tmp.polygons:
            p.material_index = mapa[p.material_index] if mapa else 0
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for o in objs:
        velho = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if velho.users == 0:
            bpy.data.meshes.remove(velho)
    obj = bpy.data.objects.new(nome, me)
    col.objects.link(obj)
    return obj


def duplicar(obj, nome, pos, rot=None, col=None, ligado=True):
    novo = obj.copy()
    if not ligado:
        novo.data = obj.data.copy()
    novo.name = nome
    novo.location = pos
    if rot is not None:
        novo.rotation_euler = rot
    (col or obj.users_collection[0]).objects.link(novo)
    return novo


def marca(nome, pos, col):
    vazio = bpy.data.objects.new(nome, None)
    vazio.location = pos
    vazio.empty_display_size = 0.15
    col.objects.link(vazio)
    return vazio
