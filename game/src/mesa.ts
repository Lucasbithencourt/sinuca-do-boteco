import * as THREE from "three";
import type { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

export type ModeloMesa = "boteco" | "tradicional";
export type PosicaoLogo = "centro" | "cabeceira" | "pe";

export interface VisualMesa {
  modelo: ModeloMesa;
  pano: string;
  madeira: string;
  redes: string;
  logo: string | null; // imagem PNG em data URL
  logoTamanho: number; // largura em cm
  logoPosicao: PosicaoLogo;
  logoGiro: number; // graus
  logoOpacidade: number; // 0..1
}

export const CORES_PANO = ["#0a6e33", "#1f4f9a", "#8e1b1b", "#5a1730", "#4b5058", "#4a2a73", "#0e7c7b", "#c26a12", "#1b1b1f"];
export const CORES_MADEIRA: [string, string][] = [
  ["Original", "#ffffff"], ["Escura", "#8a7568"], ["Avermelhada", "#ffb4a2"], ["Tabaco", "#c9a27a"], ["Preta", "#4a4442"],
];
export const CORES_REDE = ["#f2efe6", "#c62828", "#f2c200", "#1e5aa8", "#2e7d32", "#111111"];

export function mesaPadrao(): VisualMesa {
  return { modelo: "boteco", pano: "#0a6e33", madeira: "#ffffff", redes: "#f2efe6", logo: null,
    logoTamanho: 45, logoPosicao: "centro", logoGiro: 0, logoOpacidade: 0.85 };
}

export class Mesas {
  private botecoMesa: THREE.Object3D[] = [];
  private tradicional?: THREE.Object3D;
  private carregando?: Promise<THREE.Object3D>;
  private matsBoteco: Record<string, THREE.MeshStandardMaterial[]> = { pano: [], madeira: [], redes: [] };
  private matsTrad: Record<string, THREE.MeshStandardMaterial[]> = { pano: [], madeira: [] };
  private logo: THREE.Mesh;
  private texLogo?: THREE.Texture;
  private ultimaUrl: string | null = null;
  readonly centro = new THREE.Vector3();
  readonly alturaPano: number;
  readonly comprimento = 2.2;
  readonly largura = 1.1;
  private visual: VisualMesa = mesaPadrao();

  constructor(private cena: THREE.Scene, boteco: THREE.Object3D, private loader: GLTFLoader, private base: string,
    raioBola: number, alturaBola: number) {
    boteco.traverse((o) => {
      // peças da mesa do boteco (o taco e o giz em cima da tabela somem junto com ela)
      if (/^(Mesa_|Taco_Mesa|Giz)/.test(o.name) && !/^(Mesa_|Taco_Mesa|Giz)/.test(o.parent?.name ?? "")) this.botecoMesa.push(o);
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      for (const mat of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) {
        if (mat.name === "Pano_Verde") this.add(this.matsBoteco.pano, mat);
        if (mat.name === "Mogno" || mat.name === "Mogno_Escuro") this.add(this.matsBoteco.madeira, mat);
        if (mat.name === "Croche") this.add(this.matsBoteco.redes, mat);
      }
    });
    const pano = boteco.getObjectByName("Mesa_Pano");
    if (pano) new THREE.Box3().setFromObject(pano).getCenter(this.centro);
    this.alturaPano = alturaBola - raioBola;
    this.centro.y = this.alturaPano;

    const geo = new THREE.PlaneGeometry(1, 1);
    geo.rotateX(-Math.PI / 2);
    const mat = new THREE.MeshStandardMaterial({ transparent: true, roughness: 0.95, depthWrite: false,
      polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
    this.logo = new THREE.Mesh(geo, mat);
    this.logo.name = "Logo_Pano";
    this.logo.receiveShadow = true;
    this.logo.renderOrder = 1;
    this.logo.visible = false;
    cena.add(this.logo);
  }

  private add(lista: THREE.MeshStandardMaterial[], m: THREE.MeshStandardMaterial) {
    if (!lista.includes(m)) lista.push(m);
    m.userData.corOriginal ??= m.color.clone();
  }

  private async carregarTradicional(): Promise<THREE.Object3D> {
    if (this.tradicional) return this.tradicional;
    this.carregando ??= this.loader.loadAsync(`${this.base}models/mesa_tradicional.glb`).then((g) => {
      const raiz = g.scene;
      raiz.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        m.castShadow = true;
        m.receiveShadow = true;
        for (const mat of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) {
          // redes vazadas: recorte em vez de transparência (fica nítido e sem erro de ordem)
          mat.transparent = false;
          mat.alphaTest = 0.5;
          mat.depthWrite = true;
          if (mat.name === "Pano_Tradicional") this.add(this.matsTrad.pano, mat);
          if (mat.name === "Madeira_Tradicional") this.add(this.matsTrad.madeira, mat);
        }
      });
      raiz.position.set(this.centro.x, 0, this.centro.z);
      raiz.visible = false;
      this.cena.add(raiz);
      this.tradicional = raiz;
      return raiz;
    });
    return this.carregando;
  }

  async aplicar(v: VisualMesa) {
    this.visual = v;
    const trad = v.modelo === "tradicional";
    if (trad) await this.carregarTradicional();
    if (this.visual !== v) return; // mudou de novo enquanto carregava
    for (const o of this.botecoMesa) o.visible = !trad;
    if (this.tradicional) this.tradicional.visible = trad;
    const mats = trad ? this.matsTrad : this.matsBoteco;
    for (const m of mats.pano ?? []) m.color.set(v.pano);
    // madeira: a cor escolhida tinge por cima do tom original do verniz
    const tinta = new THREE.Color(v.madeira);
    for (const m of mats.madeira ?? []) m.color.copy(m.userData.corOriginal as THREE.Color).multiply(tinta);
    for (const m of this.matsBoteco.redes) m.color.set(v.redes);
    this.aplicarLogo(v);
  }

  private aplicarLogo(v: VisualMesa) {
    const mat = this.logo.material as THREE.MeshStandardMaterial;
    if (!v.logo) {
      this.logo.visible = false;
      return;
    }
    if (v.logo !== this.ultimaUrl) {
      this.ultimaUrl = v.logo;
      this.texLogo?.dispose();
      const img = new Image();
      img.onload = () => {
        const t = new THREE.Texture(img);
        t.colorSpace = THREE.SRGBColorSpace;
        t.anisotropy = 8;
        t.needsUpdate = true;
        this.texLogo = t;
        mat.map = t;
        mat.needsUpdate = true;
        this.posicionarLogo(this.visual, img.width / img.height);
      };
      img.src = v.logo;
    } else if (this.texLogo) {
      const im = this.texLogo.image as HTMLImageElement;
      this.posicionarLogo(v, im.width / im.height);
    }
  }

  private posicionarLogo(v: VisualMesa, aspecto: number) {
    if (!v.logo) return;
    const mat = this.logo.material as THREE.MeshStandardMaterial;
    mat.opacity = v.logoOpacidade;
    const w = v.logoTamanho / 100;
    this.logo.scale.set(w, 1, w / aspecto);
    const desloc = { centro: 0, cabeceira: -this.comprimento * 0.3, pe: this.comprimento * 0.3 }[v.logoPosicao];
    this.logo.position.set(this.centro.x + desloc, this.alturaPano + 0.0015, this.centro.z);
    this.logo.rotation.set(0, THREE.MathUtils.degToRad(v.logoGiro), 0);
    this.logo.visible = true;
  }
}

/** Reduz a imagem escolhida (para caber no armazenamento do navegador). */
export function lerImagem(arquivo: File, lado = 1024): Promise<string> {
  return new Promise((res, rej) => {
    const leitor = new FileReader();
    leitor.onerror = () => rej(leitor.error);
    leitor.onload = () => {
      const img = new Image();
      img.onerror = () => rej(new Error("imagem inválida"));
      img.onload = () => {
        const k = Math.min(1, lado / Math.max(img.width, img.height));
        const c = document.createElement("canvas");
        c.width = Math.round(img.width * k);
        c.height = Math.round(img.height * k);
        c.getContext("2d")!.drawImage(img, 0, 0, c.width, c.height);
        res(c.toDataURL("image/png"));
      };
      img.src = String(leitor.result);
    };
    leitor.readAsDataURL(arquivo);
  });
}
