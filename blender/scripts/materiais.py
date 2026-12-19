"""Todos os materiais do boteco num só lugar."""

import util as U


def criar(tex):
    """tex: caminhos das texturas geradas (azulejo, tv, rotulos)."""
    P = U.mat_pbr
    L = U.mat_liso
    M = {
        # --- Poly Haven (CC0) ---
        "piso": P("Piso_Ceramica", "interior_tiles", tinta="#f3e9da"),
        "parede": P("Parede_Azul", "painted_plaster_wall", tinta="#8fb5d6"),
        "parede_bege": P("Parede_Bege", "painted_plaster_wall", tinta="#efe3c6"),
        "mogno": P("Mogno", "sapele_veneer", tinta="#6e3b29", rug=0.35),
        "mogno_tabela": P("Mogno_Escuro", "lacquered_cherry_wood", tinta="#9a5a44", rug=0.28),
        "balcao_frente": P("Balcao_Laminado", "walnut_veneer", tinta="#d9a878", rug=0.4),
        "prateleira": P("Prateleira_Madeira", "kitchen_wood", rug=0.55),
        "pano": P("Pano_Verde", "scuba_suede", tinta="#0a6e33", usar_cor=False, rug=0.92,
                  normal_forca=0.35),
        "porta_aco": P("Porta_Aco", "painted_metal_shutter", tinta="#c9ccd0", metal=0.6),
        "forro": P("Forro_PVC", "white_planks_clean", tinta="#f4f4f0"),
        "granito": P("Granito", "granite_tile_03", tinta="#6d6660", rug=0.25),
        # --- gerados ---
        "azulejo": U.mat_imagem("Azulejo_Branco", tex["azulejo"], rug=0.15),
        "tela_tv": U.mat_imagem("Tela_TV", tex["tv"], rug=0.2, emissao=1.2),
        "rotulos": U.mat_imagem("Rotulos", tex["rotulos"], rug=0.5),
        # --- lisos ---
        "madreperola": L("Madreperola", "#efe9dc", rug=0.2),
        "borracha_preta": L("Borracha_Preta", "#151515", rug=0.8),
        "couro": L("Couro_Preto", "#1b1411", rug=0.55),
        "croche": L("Croche", "#f1ead6", rug=0.95),
        "giz_branco": L("Giz_Branco", "#e9eee9", rug=0.9),
        "giz_azul": L("Giz_Azul", "#2a63c6", rug=0.9),
        "placa_branca": L("Placa_Branca", "#f2f0ea", rug=0.4),
        "tinta_preta": L("Tinta_Preta", "#141414", rug=0.6),
        "tinta_vermelha": L("Tinta_Vermelha", "#c01818", rug=0.6),
        "tinta_azul": L("Tinta_Azul", "#1f3f9a", rug=0.6),
        "amarelo_placa": L("Amarelo_Placa", "#f5d21c", rug=0.5),
        "inox": L("Inox", "#c9ccd0", rug=0.25, metal=1.0),
        "aluminio": L("Aluminio", "#b9bcc0", rug=0.35, metal=1.0),
        "cromado": L("Cromado", "#e6e8ea", rug=0.08, metal=1.0),
        "metal_preto": L("Metal_Preto", "#202020", rug=0.5, metal=0.8),
        "eletroduto": L("Eletroduto", "#9a9a96", rug=0.5),
        "caixa_luz": L("Caixa_Luz", "#e6e4de", rug=0.5),
        "madeira_clara": L("Madeira_Clara", "#d8b27a", rug=0.4),
        "cabo_taco": L("Cabo_Taco", "#2a1510", rug=0.35),
        "anel_taco": L("Anel_Taco", "#d8d2c0", rug=0.3),
        "virola": L("Virola", "#f4f2ea", rug=0.3),
        "vidro": L("Vidro", "#dff0ee", rug=0.05, alfa=0.18),
        "vidro_verde": L("Vidro_Verde", "#1d5b2a", rug=0.08, alfa=0.75),
        "vidro_ambar": L("Vidro_Ambar", "#6b3508", rug=0.08, alfa=0.85),
        "vidro_transp": L("Vidro_Garrafa", "#cfe1d6", rug=0.05, alfa=0.35),
        "liquido_ambar": L("Liquido_Ambar", "#a8621a", rug=0.1, alfa=0.85),
        "plastico_azul": L("Plastico_Azul", "#1f5fb8", rug=0.45),
        "plastico_vermelho": L("Plastico_Vermelho", "#c8231d", rug=0.45),
        "plastico_amarelo": L("Plastico_Amarelo", "#f2c21b", rug=0.45),
        "plastico_branco": L("Plastico_Branco", "#f1f1ee", rug=0.45),
        "geladeira": L("Geladeira", "#1b1b1d", rug=0.4, metal=0.3),
        "lata": L("Lata", "#c8cdd2", rug=0.25, metal=1.0),
        "lata_verm": L("Lata_Verm", "#c4161c", rug=0.3, metal=0.6),
        "lata_azul": L("Lata_Azul", "#1e4fa8", rug=0.3, metal=0.6),
        "lata_amar": L("Lata_Amar", "#e7b512", rug=0.3, metal=0.6),
        "lampada": L("Lampada", "#fff6e2", rug=0.3, emissao=8.0),
        "luz_geladeira": L("Luz_Geladeira", "#f4fbff", rug=0.5, emissao=1.2),
        "fluorescente": L("Fluorescente", "#eef6ff", rug=0.3, emissao=10.0),
        "cupula_verde": L("Cupula_Verde", "#1f5a33", rug=0.35, metal=0.5),
        "quadro_branco": L("Quadro_Branco", "#f6f6f3", rug=0.12),
        "relogio_face": L("Relogio_Face", "#f7f5ee", rug=0.3),
        "coxinha": L("Coxinha", "#c9813a", rug=0.7),
        "pastel": L("Pastel", "#e0b35d", rug=0.6),
        "ovo_rosa": L("Ovo_Rosa", "#e86aa0", rug=0.4),
        "amendoim": L("Amendoim", "#b77a3e", rug=0.8),
        "lixeira": L("Lixeira", "#f2c21b", rug=0.5),
        "calcada": L("Calcada", "#6d6a66", rug=0.9),
        "noite": L("Rua_Noite", "#0b1020", rug=1.0, emissao=0.3),
        "papel": L("Papel", "#f5f1e4", rug=0.8),
        "fio": L("Fio", "#1a1a1a", rug=0.6),
    }
    # bolas da sinuca brasileira (resina brilhante)
    from mesa import CORES_BOLAS
    for nome, cor in CORES_BOLAS.items():
        M[f"bola_{nome}"] = L(f"Bola_{nome}", cor, rug=0.06)
    return M
