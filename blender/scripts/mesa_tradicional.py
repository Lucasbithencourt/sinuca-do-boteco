"""Mesa tradicional (modelo baixado do Sketchfab, CC-BY 4.0 — ver CREDITOS.md).

Deixa a mesa pronta para o jogo:
  - tira luminária, tacos e bolas americanas (o jogo usa as bolas da sinuca brasileira);
  - gira e escala para o pano ter o mesmo tamanho e altura da mesa do boteco
    (2,20 x 1,10 m, pano a 0,80 m, comprimento no eixo X);
  - separa o pano num material próprio ("Pano_Tradicional"), em tons de cinza,
    para o jogo pintar com a cor que o jogador escolher;
  - a madeira fica em "Madeira_Tradicional" (o jogo tinge por cima);
  - reduz as texturas de 4096 para 2048 e exporta em WebP.

Rodar:
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \\
      --python blender/scripts/mesa_tradicional.py
"""

import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(__file__))
import util as U  # noqa: E402

ORIGEM = os.path.join(U.RAIZ, "blender", "modelos_originais", "mesa_tradicional.glb")
SAIDA = os.path.join(U.RAIZ, "game", "public", "models", "mesa_tradicional.glb")
PANO_Z_ORIG = 0.761
PANO_COMP_ORIG = 2.284   # eixo Y no modelo original
ALVO_COMP = 2.20
ALVO_Z = 0.80


def principal():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=ORIGEM)
    mesa = None
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name.startswith("pooltable"):
            mesa = o
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o != mesa:
            bpy.data.objects.remove(o, do_unlink=True)
    # assa transformações e solta dos nós vazios
    mesa.data.transform(mesa.matrix_world)
    mesa.parent = None
    mesa.matrix_world = Matrix.Identity(4)
    for o in list(bpy.data.objects):
        if o != mesa:
            bpy.data.objects.remove(o, do_unlink=True)

    s = ALVO_COMP / PANO_COMP_ORIG
    sz = ALVO_Z / PANO_Z_ORIG
    M = Matrix.Diagonal((s, s, sz, 1.0)) @ Matrix.Rotation(np.pi / 2, 4, "Z")
    mesa.data.transform(M)
    mesa.name = "MesaTrad"
    mesa.data.name = "MesaTrad"

    mat_orig = mesa.data.materials[0]
    for n in mat_orig.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image.size[0] > 2048:
            n.image.scale(2048, 2048)
    no_cor = next(n for n in mat_orig.node_tree.nodes if n.type == "TEX_IMAGE"
                  and any(l.to_socket.name == "Base Color" for l in n.outputs[0].links))
    img = no_cor.image
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)

    # cada face: cor da textura no centro das UVs -> verde = pano
    me = mesa.data
    uv = me.uv_layers.active.data
    pano = []
    for p in me.polygons:
        u = np.mean([uv[i].uv[0] for i in p.loop_indices]) % 1.0
        v = np.mean([uv[i].uv[1] for i in p.loop_indices]) % 1.0
        r, g, b, _ = px[int(v * (h - 1)), int(u * (w - 1))]
        if g > r * 1.25 and g > b * 1.05 and g > 0.03:
            pano.append(p.index)
    print("faces de pano:", len(pano), "de", len(me.polygons))

    mat_orig.name = "Madeira_Tradicional"
    mat_pano = mat_orig.copy()
    mat_pano.name = "Pano_Tradicional"
    # textura do pano em cinza claro (o jogo multiplica pela cor escolhida)
    img_pano = img.copy()
    img_pano.name = "Pano_Tradicional_Cor"
    if tuple(img_pano.size) != (w, h):
        img_pano.scale(w, h)
    lum = px[..., :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    verde = (px[..., 1] > px[..., 0] * 1.25)
    media = lum[verde].mean() if verde.any() else lum.mean()
    cinza = np.clip(lum / max(media, 1e-4) * 0.8, 0, 1)
    px2 = px.copy()
    px2[..., 0] = px2[..., 1] = cinza
    px2[..., 2] = cinza * 0.995  # evita imagem de 1 canal no WebP
    img_pano.pixels.foreach_set(px2.ravel())
    img_pano.pack()
    for n in mat_pano.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image == img:
            n.image = img_pano
    cor_padrao = px[verde][:, :3].mean(0) if verde.any() else np.array([0.05, 0.3, 0.1])
    print("cor média do pano:", np.round(cor_padrao, 3))
    me.materials.append(mat_pano)
    for i in pano:
        me.polygons[i].material_index = 1
    mesa["cor_pano_padrao"] = [round(float(x), 4) for x in cor_padrao]

    bpy.ops.export_scene.gltf(
        filepath=SAIDA, export_format="GLB", export_image_format="WEBP", export_image_quality=80,
        export_extras=True, export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    print("EXPORTADO", f"{os.path.getsize(SAIDA) / 1e6:.1f} MB")

    # prévia
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 900; sc.render.resolution_y = 600
    wld = bpy.data.worlds.new("W"); sc.world = wld
    wld.use_nodes = True
    wld.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.52, 0.55, 1)
    sol = bpy.data.lights.new("Sol", "SUN"); sol.energy = 3
    so = bpy.data.objects.new("Sol", sol); so.rotation_euler = (0.6, 0.2, 0.7); sc.collection.objects.link(so)
    cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam)
    cam.location = (2.2, -2.4, 1.9)
    from mathutils import Vector
    cam.rotation_euler = (Vector((0, 0, 0.6)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    # pinta o pano de vermelho só na prévia, para conferir a separação
    bsdf = next(n for n in mat_pano.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    mix = mat_pano.node_tree.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = (0.6, 0.05, 0.05, 1)
    lig = bsdf.inputs["Base Color"].links[0]
    mat_pano.node_tree.links.new(lig.from_socket, mix.inputs[6])
    mat_pano.node_tree.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    sc.render.filepath = os.path.join(U.RAIZ, "blender", "renders", "_tmp_mesa_tradicional.png")
    bpy.ops.render.render(write_still=True)
    print("FIM OK")


principal()
