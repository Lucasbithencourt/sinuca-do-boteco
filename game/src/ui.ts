import { CAMPOS, MATIZES_PELE, visualPadrao, type NomeAnimacao, type TipoPersonagem, type Visual } from "./personagens";
import { CORES_MADEIRA, CORES_PANO, CORES_REDE, lerImagem, mesaPadrao, type VisualMesa } from "./mesa";

export interface Config {
  jogadores: [Visual, Visual];
  mesa: VisualMesa;
}

const CHAVE = "sinuca-do-boteco.config.v1";

export function carregarConfig(): Config {
  const padrao: Config = {
    jogadores: [visualPadrao("sapo", "Jogador 1"), visualPadrao("pinguim", "Jogador 2")],
    mesa: mesaPadrao(),
  };
  try {
    const salvo = JSON.parse(localStorage.getItem(CHAVE) ?? "null") as Partial<Config> | null;
    if (!salvo) return padrao;
    const j = (salvo.jogadores ?? []) as Visual[];
    return {
      jogadores: [0, 1].map((i) => {
        const base = visualPadrao(j[i]?.tipo ?? padrao.jogadores[i].tipo, padrao.jogadores[i].nome);
        return { ...base, ...j[i], cores: { ...base.cores, ...(j[i]?.cores ?? {}) } };
      }) as [Visual, Visual],
      mesa: { ...padrao.mesa, ...(salvo.mesa ?? {}) },
    };
  } catch {
    return padrao;
  }
}

export function salvarConfig(c: Config) {
  try {
    localStorage.setItem(CHAVE, JSON.stringify(c));
  } catch {
    // imagem grande demais para o navegador guardar: salva sem o logo
    localStorage.setItem(CHAVE, JSON.stringify({ ...c, mesa: { ...c.mesa, logo: null } }));
  }
}

export interface Acoes {
  jogador(i: number, v: Visual, trocouBicho: boolean): void;
  mesa(v: VisualMesa): void;
  animar(i: number, nome: NomeAnimacao): void;
}

const ANIMACOES: [NomeAnimacao, string][] = [
  ["Parado", "Parado"], ["Mirando", "Mirando"], ["Tacada", "Tacada"],
  ["Comemorando", "Comemorando"], ["Lamentando", "Lamentando"], ["Andando", "Andando"],
];

function el<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, ...filhos: (Node | string)[]) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") e.className = v;
    else e.setAttribute(k, v);
  }
  e.append(...filhos);
  return e;
}

export function criarPainel(config: Config, acoes: Acoes) {
  let aba = 0;
  const botao = el("button", { class: "abrir-painel", type: "button" }, "Personalizar");
  const painel = el("aside", { class: "painel", "aria-label": "Personalizar jogadores e mesa" });
  document.body.append(botao, painel);
  botao.onclick = () => {
    painel.classList.toggle("aberto");
    botao.textContent = painel.classList.contains("aberto") ? "Fechar" : "Personalizar";
  };

  const salvar = () => salvarConfig(config);

  function linhaCores(rotulo: string, atual: string, amostras: string[], aoEscolher: (hex: string) => void) {
    const linha = el("div", { class: "campo" }, el("label", {}, rotulo));
    const grupo = el("div", { class: "amostras" });
    for (const hex of amostras) {
      const b = el("button", { type: "button", class: "amostra" + (hex.toLowerCase() === atual.toLowerCase() ? " ativa" : ""),
        title: hex, "aria-label": `${rotulo}: ${hex}` });
      b.style.background = hex;
      b.onclick = () => aoEscolher(hex);
      grupo.append(b);
    }
    const livre = el("input", { type: "color", value: atual, title: "Outra cor", "aria-label": `${rotulo}: outra cor` }) as HTMLInputElement;
    livre.oninput = () => aoEscolher(livre.value);
    grupo.append(livre);
    linha.append(grupo);
    return linha;
  }

  function opcoes<T extends string>(rotulo: string, atual: T, lista: [T, string][], aoEscolher: (v: T) => void) {
    const linha = el("div", { class: "campo" }, el("label", {}, rotulo));
    const grupo = el("div", { class: "opcoes" });
    for (const [v, nome] of lista) {
      const b = el("button", { type: "button", class: v === atual ? "ativa" : "" }, nome);
      b.onclick = () => aoEscolher(v);
      grupo.append(b);
    }
    linha.append(grupo);
    return linha;
  }

  function abaJogador(i: number) {
    const v = config.jogadores[i];
    const mudar = (novo: Partial<Visual>, trocouBicho = false) => {
      config.jogadores[i] = trocouBicho ? { ...visualPadrao(novo.tipo as TipoPersonagem, v.nome), nome: v.nome } : { ...v, ...novo };
      salvar();
      acoes.jogador(i, config.jogadores[i], trocouBicho);
      desenhar();
    };
    const frag = el("div");
    const nome = el("input", { type: "text", value: v.nome, maxlength: "16", "aria-label": "Nome do jogador" }) as HTMLInputElement;
    nome.onchange = () => {
      config.jogadores[i] = { ...v, nome: nome.value.trim() || `Jogador ${i + 1}` };
      salvar();
      acoes.jogador(i, config.jogadores[i], false);
      desenhar();
    };
    frag.append(el("div", { class: "campo" }, el("label", {}, "Nome"), nome));
    frag.append(opcoes("Personagem", v.tipo, [["sapo", "Sapo"], ["pinguim", "Pinguim"]], (t) => {
      if (t !== v.tipo) mudar({ tipo: t }, true);
    }));
    if (v.tipo === "sapo") {
      const linha = el("div", { class: "campo" }, el("label", {}, "Cor da pele"));
      const grupo = el("div", { class: "opcoes" });
      for (const [nomeM, graus] of MATIZES_PELE) {
        const b = el("button", { type: "button", class: graus === v.matiz ? "ativa" : "" }, nomeM);
        b.onclick = () => mudar({ matiz: graus });
        grupo.append(b);
      }
      const faixa = el("input", { type: "range", min: "-180", max: "180", step: "5", value: String(v.matiz), "aria-label": "Ajuste fino da cor da pele" }) as HTMLInputElement;
      faixa.oninput = () => {
        config.jogadores[i] = { ...config.jogadores[i], matiz: Number(faixa.value) };
        acoes.jogador(i, config.jogadores[i], false);
      };
      faixa.onchange = () => { salvar(); desenhar(); };
      linha.append(grupo, faixa);
      frag.append(linha);
    }
    for (const campo of CAMPOS[v.tipo]) {
      if (campo.chave === "bone" && v.chapeu !== "bone") continue;
      if (campo.chave === "fita" && v.chapeu !== "malandro") continue;
      if (campo.chave === "chinelo" && !v.chinelo) continue;
      frag.append(linhaCores(campo.rotulo, v.cores[campo.chave] ?? "#ffffff", campo.amostras,
        (hex) => mudar({ cores: { ...v.cores, [campo.chave]: hex } })));
    }
    frag.append(opcoes("Na cabeça", v.chapeu, [["nenhum", "Nada"], ["malandro", "Chapéu de malandro"], ["bone", "Boné"]],
      (c) => mudar({ chapeu: c })));
    const extras = el("div", { class: "campo" }, el("label", {}, "Acessórios"));
    const grupo = el("div", { class: "opcoes" });
    const itens: [keyof Visual, string][] = [["oculos", "Óculos escuros"], ["bigode", "Bigode"], ["palito", "Palito na boca"],
      ["corrente", "Corrente de ouro"], ["chinelo", "Chinelo"]];
    for (const [k, rot] of itens) {
      const ativo = Boolean(v[k]);
      const b = el("button", { type: "button", class: ativo ? "ativa" : "", "aria-pressed": String(ativo) }, rot);
      b.onclick = () => mudar({ [k]: !ativo } as Partial<Visual>);
      grupo.append(b);
    }
    extras.append(grupo);
    frag.append(extras);
    const anims = el("div", { class: "campo" }, el("label", {}, "Ver animação"));
    const ga = el("div", { class: "opcoes" });
    for (const [n, rot] of ANIMACOES) {
      const b = el("button", { type: "button" }, rot);
      b.onclick = () => acoes.animar(i, n);
      ga.append(b);
    }
    anims.append(ga);
    frag.append(anims);
    return frag;
  }

  function abaMesa() {
    const v = config.mesa;
    const mudar = (novo: Partial<VisualMesa>) => {
      config.mesa = { ...config.mesa, ...novo };
      salvar();
      acoes.mesa(config.mesa);
      desenhar();
    };
    const frag = el("div");
    frag.append(opcoes("Modelo", v.modelo, [["boteco", "Mesa do boteco"], ["tradicional", "Mesa tradicional"]], (m) => mudar({ modelo: m })));
    frag.append(linhaCores("Cor do pano", v.pano, CORES_PANO, (hex) => mudar({ pano: hex })));
    frag.append(opcoes("Madeira", v.madeira, CORES_MADEIRA.map(([n, h]) => [h, n] as [string, string]), (h) => mudar({ madeira: h })));
    if (v.modelo === "boteco") frag.append(linhaCores("Redes de crochê", v.redes, CORES_REDE, (hex) => mudar({ redes: hex })));

    const logo = el("div", { class: "campo" }, el("label", {}, "Imagem no pano (PNG)"));
    const arquivo = el("input", { type: "file", accept: "image/png,image/webp,image/jpeg", "aria-label": "Escolher imagem para o pano" }) as HTMLInputElement;
    const aviso = el("small", { class: "aviso" });
    arquivo.onchange = async () => {
      const f = arquivo.files?.[0];
      if (!f) return;
      try {
        mudar({ logo: await lerImagem(f) });
      } catch {
        aviso.textContent = "Não consegui abrir essa imagem.";
      }
    };
    logo.append(arquivo, aviso);
    if (v.logo) {
      const tam = el("input", { type: "range", min: "10", max: "100", step: "1", value: String(v.logoTamanho), "aria-label": "Tamanho da imagem" }) as HTMLInputElement;
      tam.oninput = () => { config.mesa = { ...config.mesa, logoTamanho: Number(tam.value) }; acoes.mesa(config.mesa); };
      tam.onchange = () => { salvar(); desenhar(); };
      const op = el("input", { type: "range", min: "0.2", max: "1", step: "0.05", value: String(v.logoOpacidade), "aria-label": "Transparência da imagem" }) as HTMLInputElement;
      op.oninput = () => { config.mesa = { ...config.mesa, logoOpacidade: Number(op.value) }; acoes.mesa(config.mesa); };
      op.onchange = () => { salvar(); };
      logo.append(el("small", {}, `Tamanho: ${v.logoTamanho} cm`), tam, el("small", {}, "Transparência"), op);
      const remover = el("button", { type: "button", class: "perigo" }, "Tirar imagem");
      remover.onclick = () => mudar({ logo: null });
      frag.append(logo);
      frag.append(opcoes("Posição", v.logoPosicao, [["cabeceira", "Cabeceira"], ["centro", "Centro"], ["pe", "Pé da mesa"]], (p) => mudar({ logoPosicao: p })));
      frag.append(opcoes("Girar", String(v.logoGiro), [["0", "0°"], ["90", "90°"], ["180", "180°"], ["270", "270°"]], (g) => mudar({ logoGiro: Number(g) })));
      frag.append(remover);
    } else {
      frag.append(logo);
    }
    return frag;
  }

  function desenhar() {
    painel.replaceChildren();
    const abas = el("div", { class: "abas", role: "tablist" });
    const nomes = [config.jogadores[0].nome, config.jogadores[1].nome, "Mesa"];
    nomes.forEach((n, k) => {
      const b = el("button", { type: "button", role: "tab", class: k === aba ? "ativa" : "", "aria-selected": String(k === aba) }, n);
      b.onclick = () => { aba = k; desenhar(); };
      abas.append(b);
    });
    painel.append(abas, aba < 2 ? abaJogador(aba) : abaMesa());
  }
  desenhar();
}
