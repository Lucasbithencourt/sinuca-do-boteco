"""Ferramentas de esqueleto (rig) e animação para os personagens.

As poses são descritas por DIREÇÕES de osso no espaço do personagem
(frente = -Y, esquerda = +X, cima = +Z). Ex.: {"UpperArm.L": (0.2, 0, -1)}
deixa o braço esquerdo apontando para baixo. Assim fica fácil criar
e ajustar animações sem lidar com eixos locais de cada osso.
"""

import math

import bpy
from mathutils import Matrix, Quaternion, Vector

FPS = 30


def criar_armadura(nome, ossos, col):
    """ossos: lista de (nome, cabeça, cauda, pai, deforma, alinhar_roll)."""
    dados = bpy.data.armatures.new(nome)
    arm = bpy.data.objects.new(nome, dados)
    col.objects.link(arm)
    dados.display_type = "STICK"
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects:
        if o:
            o.select_set(o == arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = dados.edit_bones
    for nome_o, cab, cau, pai, deforma, roll in ossos:
        b = eb.new(nome_o)
        b.head = Vector(cab)
        b.tail = Vector(cau)
        b.use_deform = deforma
        if pai:
            b.parent = eb[pai]
            b.use_connect = False
        if roll is not None:
            b.align_roll(Vector(roll))
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return arm


def ordem_hierarquia(arm):
    raizes = [b for b in arm.data.bones if b.parent is None]
    ordem, fila = [], list(raizes)
    while fila:
        b = fila.pop(0)
        ordem.append(b.name)
        fila.extend(b.children)
    return ordem


def zerar(arm):
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def posar(arm, pose):
    """pose: {"dir": {osso: vetor ou função(arm)->vetor}, "loc": {osso: (x,y,z)},
               "giro": {osso: graus de torção em torno do próprio eixo}}"""
    zerar(arm)
    for osso, loc in pose.get("loc", {}).items():
        # deslocamento dado no espaço do personagem (x, y, z do mundo)
        rot = arm.data.bones[osso].matrix_local.to_3x3()
        arm.pose.bones[osso].location = rot.inverted() @ Vector(loc)
    bpy.context.view_layer.update()
    dirs = pose.get("dir", {})
    giros = pose.get("giro", {})
    poss = pose.get("pos", {})
    palmas = pose.get("palma", {})
    for nome in ordem_hierarquia(arm):
        if nome not in dirs and nome not in giros and nome not in poss and nome not in palmas:
            continue
        pb = arm.pose.bones[nome]
        bpy.context.view_layer.update()
        atual = pb.matrix.copy()
        rot = atual.to_3x3()
        if nome in dirs:
            alvo = dirs[nome]
            alvo = Vector(alvo(arm) if callable(alvo) else alvo).normalized()
            q = rot.col[1].normalized().rotation_difference(alvo)
            rot = q.to_matrix() @ rot
        if nome in palmas:
            # gira em torno do osso para a palma (-Z local) olhar para `n`
            n = palmas[nome]
            n = Vector(n(arm) if callable(n) else n)
            y = rot.col[1].normalized()
            n = (n - y * n.dot(y))
            if n.length > 1e-6:
                atual_p = -rot.col[2].normalized()
                ang = atual_p.angle(n.normalized())
                if atual_p.cross(n).dot(y) < 0:
                    ang = -ang
                rot = Matrix.Rotation(ang, 3, y) @ rot
        if nome in giros:
            eixo = rot.col[1].normalized()
            rot = Matrix.Rotation(math.radians(giros[nome]), 3, eixo) @ rot
        M = rot.to_4x4()
        if nome in poss:
            alvo = poss[nome]
            M.translation = Vector(alvo(arm) if callable(alvo) else alvo)
        else:
            M.translation = atual.translation
        pb.matrix = M
    bpy.context.view_layer.update()
    # dedos: dobra local (negativo fecha a mão)
    for nome, graus in pose.get("curl", {}).items():
        arm.pose.bones[nome].rotation_quaternion = Quaternion((1, 0, 0), math.radians(graus))
    bpy.context.view_layer.update()


def ik(sup, inf, alvo, polo):
    """IK de dois ossos: devolve {sup: dir, inf: dir} para que a ponta de `inf`
    chegue em `alvo`, dobrando a articulação para o lado de `polo` (direção)."""
    polo = Vector(polo).normalized()

    def A(arm):
        return Vector(alvo(arm) if callable(alvo) else alvo)

    def d_sup(arm):
        alvo_ = A(arm)
        S = arm.pose.bones[sup].matrix.translation.copy()
        L1 = arm.pose.bones[sup].length
        L2 = arm.pose.bones[inf].length
        D = alvo_ - S
        d = min(max(D.length, abs(L1 - L2) + 1e-4), (L1 + L2) * 0.999)
        u = D.normalized()
        p = (polo - u * polo.dot(u)).normalized()
        ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
        a = math.acos(max(-1, min(1, ca)))
        return tuple(u * math.cos(a) + p * math.sin(a))

    def d_inf(arm):
        H = arm.pose.bones[inf].matrix.translation.copy()
        return tuple(A(arm) - H)

    return {sup: d_sup, inf: d_inf}


def no_osso(osso, ponto_repouso):
    """Ponto preso a um osso: dado em coordenadas de repouso, devolve função
    que dá a posição atual (segue o osso quando ele se move)."""
    p = Vector(ponto_repouso)

    def f(arm):
        pb = arm.pose.bones[osso]
        return pb.matrix @ arm.data.bones[osso].matrix_local.inverted() @ p
    return f


def dir_no_osso(osso, dir_repouso):
    d = Vector(dir_repouso)

    def f(arm):
        pb = arm.pose.bones[osso]
        R_ = pb.matrix.to_3x3() @ arm.data.bones[osso].matrix_local.to_3x3().inverted()
        return R_ @ d
    return f


def pos_osso(arm, nome, ponta=False):
    pb = arm.pose.bones[nome]
    return arm.matrix_world @ (pb.tail if ponta else pb.head)


def nova_acao(arm, nome):
    acao = bpy.data.actions.new(nome)
    acao.use_fake_user = True
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = acao
    return acao


_ultimo = {}


def chave(arm, quadro, ossos_loc=("Root", "Hips", "Taco")):
    """Grava a pose atual no quadro (rotação de todos os ossos)."""
    for pb in arm.pose.bones:
        q = pb.rotation_quaternion.copy()
        ant = _ultimo.get(pb.name)
        if ant is not None and ant.dot(q) < 0:  # evita giro de 360° na interpolação
            q.negate()
            pb.rotation_quaternion = q
        _ultimo[pb.name] = q
        pb.keyframe_insert("rotation_quaternion", frame=quadro)
        if pb.name in ossos_loc:
            pb.keyframe_insert("location", frame=quadro)


def animar(arm, nome, chaves, ciclo=False):
    """chaves: lista de (quadro, pose). Se ciclo, repete a 1ª pose no fim."""
    _ultimo.clear()
    acao = nova_acao(arm, nome)
    for quadro, pose in chaves:
        posar(arm, pose)
        chave(arm, quadro)
    if ciclo:
        posar(arm, chaves[0][1])
        chave(arm, chaves[-1][0] + (chaves[1][0] - chaves[0][0]))
    return acao


def misturar(*poses, pesos=None):
    """Combina poses: direções somadas com pesos (para variações sutis)."""
    pesos = pesos or [1 / len(poses)] * len(poses)
    out = {"dir": {}, "loc": {}, "giro": {}}
    for chave_ in ("dir", "loc"):
        nomes = set().union(*[p.get(chave_, {}).keys() for p in poses])
        for n in nomes:
            acc = Vector((0, 0, 0))
            for p, w in zip(poses, pesos):
                v = p.get(chave_, {}).get(n)
                if v is None or callable(v):
                    continue
                acc += Vector(v).normalized() * w if chave_ == "dir" else Vector(v) * w
            out[chave_][n] = tuple(acc)
    for p in poses:
        for n, v in p.get("dir", {}).items():
            if callable(v):
                out["dir"][n] = v
    for p, w in zip(poses, pesos):
        for n, g in p.get("giro", {}).items():
            out["giro"][n] = out["giro"].get(n, 0) + g * w
    return out


def com(pose, **mudancas):
    """Cópia da pose com alterações: com(p, dir={...}, loc={...})."""
    nova = {k: dict(v) for k, v in pose.items()}
    for k, v in mudancas.items():
        nova.setdefault(k, {}).update(v)
    return nova
