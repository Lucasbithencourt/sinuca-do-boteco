"""Texturas geradas por código (azulejo, tela da TV, rótulos).
As texturas de material realista vêm do Poly Haven (ver util.mat_pbr)."""

import os

import bpy
import numpy as np

from util import TEX_GERADAS


def _salvar(nome, rgb):
    """rgb: array (h, w, 3) em sRGB 0–1. Salva PNG e devolve o caminho."""
    os.makedirs(TEX_GERADAS, exist_ok=True)
    h, w, _ = rgb.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(rgb, 0, 1)
    img = bpy.data.images.new(nome, w, h, alpha=False)
    img.pixels.foreach_set(rgba[::-1].ravel())  # Blender guarda de baixo para cima
    caminho = os.path.join(TEX_GERADAS, nome + ".png")
    img.filepath_raw = caminho
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return caminho


def _ruido(n, escala, rng):
    """Ruído suave e repetível (tileable) n×n."""
    g = rng.random((escala, escala))
    x = np.arange(n) * escala / n
    i0 = np.floor(x).astype(int)
    f = x - i0
    f = f * f * (3 - 2 * f)
    i1 = (i0 + 1) % escala
    a = g[np.ix_(i0, i0)] * (1 - f)[None, :] + g[np.ix_(i0, i1)] * f[None, :]
    b = g[np.ix_(i1, i0)] * (1 - f)[None, :] + g[np.ix_(i1, i1)] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]


def azulejo(n=1024, ladrilhos=4, cor=(0.93, 0.93, 0.90), rejunte=(0.72, 0.71, 0.68)):
    """Azulejo branco 20×20: `ladrilhos` por lado (1024 px = 0,8 m)."""
    rng = np.random.default_rng(7)
    img = np.ones((n, n, 3)) * np.array(cor)
    lado = n // ladrilhos
    for i in range(ladrilhos):
        for j in range(ladrilhos):
            var = rng.normal(0, 0.015)
            img[i * lado:(i + 1) * lado, j * lado:(j + 1) * lado] += var
    img += (_ruido(n, 64, rng)[..., None] - 0.5) * 0.03
    # brilho mais claro no centro de cada peça (esmalte)
    yy, xx = np.mgrid[0:n, 0:n] % lado / lado - 0.5
    img += (0.25 - (xx ** 2 + yy ** 2))[..., None] * 0.04
    esp = max(3, n // 200)
    for k in range(ladrilhos + 1):
        p = k * lado
        img[max(0, p - esp):p + esp, :] = rejunte
        img[:, max(0, p - esp):p + esp] = rejunte
    sujeira = _ruido(n, 8, rng)[..., None]
    img *= 1 - np.clip(sujeira - 0.6, 0, 1) * 0.25
    return _salvar("azulejo_branco", img)


def tela_tv(w=512, h=384):
    """Imagem de um jogo de futebol na TV de tubo (campo + linhas + jogadores)."""
    rng = np.random.default_rng(3)
    img = np.zeros((h, w, 3))
    faixas = (np.arange(w) // (w // 10)) % 2
    img[...] = np.where(faixas[None, :, None] == 0, (0.15, 0.55, 0.18), (0.12, 0.48, 0.15))
    branco = (0.95, 0.95, 0.95)
    m = 30
    img[m:m + 3, m:w - m] = branco
    img[h - m - 3:h - m, m:w - m] = branco
    img[m:h - m, m:m + 3] = branco
    img[m:h - m, w - m - 3:w - m] = branco
    img[m:h - m, w // 2 - 1:w // 2 + 2] = branco
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt((xx - w / 2) ** 2 + (yy - h / 2) ** 2)
    img[(r > 44) & (r < 47)] = branco
    for k in range(18):
        cx, cy = rng.integers(60, w - 60), rng.integers(60, h - 60)
        cor = (0.9, 0.85, 0.1) if k < 9 else (0.85, 0.1, 0.1)
        img[cy - 5:cy + 5, cx - 3:cx + 3] = cor
    # placar no canto
    img[8:28, 8:120] = (0.05, 0.05, 0.25)
    # linhas de varredura de TV de tubo
    img[::3] *= 0.82
    return _salvar("tela_tv", img)


def rotulos(n=512):
    """Atlas 4×4 de rótulos de garrafa inventados (cores e faixas)."""
    rng = np.random.default_rng(11)
    img = np.ones((n, n, 3))
    c = n // 4
    paletas = [
        ((0.95, 0.92, 0.80), (0.75, 0.1, 0.1)), ((0.1, 0.2, 0.5), (0.95, 0.8, 0.2)),
        ((0.9, 0.85, 0.2), (0.1, 0.4, 0.15)), ((0.15, 0.15, 0.15), (0.85, 0.7, 0.3)),
        ((0.8, 0.1, 0.1), (0.95, 0.95, 0.9)), ((0.95, 0.95, 0.95), (0.1, 0.3, 0.6)),
        ((0.55, 0.25, 0.1), (0.95, 0.85, 0.6)), ((0.2, 0.45, 0.2), (0.95, 0.9, 0.7)),
    ]
    for i in range(4):
        for j in range(4):
            fundo, destaque = paletas[(i * 4 + j) % len(paletas)]
            bloco = np.ones((c, c, 3)) * np.array(fundo)
            # faixa central e "nome" em blocos
            y0 = int(c * rng.uniform(0.3, 0.45))
            bloco[y0:y0 + c // 5] = destaque
            for k in range(rng.integers(3, 7)):
                x = int(c * 0.15 + k * c * 0.12)
                bloco[y0 + c // 15:y0 + c // 7, x:x + int(c * 0.08)] = fundo
            bloco[int(c * 0.75):int(c * 0.8), int(c * 0.2):int(c * 0.8)] = destaque
            bloco[:4] = destaque
            bloco[-4:] = destaque
            img[i * c:(i + 1) * c, j * c:(j + 1) * c] = bloco
    return _salvar("rotulos", img)
