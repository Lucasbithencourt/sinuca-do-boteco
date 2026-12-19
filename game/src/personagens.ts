import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import * as SkeletonUtils from "three/examples/jsm/utils/SkeletonUtils.js";

export type TipoPersonagem = "sapo" | "pinguim";
export type Chapeu = "nenhum" | "malandro" | "bone";
export type NomeAnimacao = "Parado" | "Mirando" | "Tacada" | "Comemorando" | "Lamentando" | "Andando";

export interface Visual {
  tipo: TipoPersonagem;
  nome: string;
  cores: Record<string, string>;
  matiz: number; // giro de cor da pele (graus), só o sapo usa
  chapeu: Chapeu;
  oculos: boolean;
  bigode: boolean;
  palito: boolean;
  corrente: boolean;
  chinelo: boolean;
}

export interface CampoCor {
  chave: string;
  rotulo: string;
  materiais: string[];
  amostras: string[];
}

const CORES_ROUPA = ["#1b1b1f", "#f2efe6", "#c62828", "#1e5aa8", "#2e7d32", "#f9a825", "#6a1b9a", "#ef6c00", "#8d6e63", "#ec407a"];
const CORES_ACESS = ["#1d9b4a", "#f2c200", "#1e5aa8", "#c62828", "#f2f2f2", "#111111", "#ec407a"];

const COMUNS: CampoCor[] = [
  { chave: "taco", rotulo: "Cabo do taco", materiais: ["Taco_Cabo"], amostras: ["#3b1d12", "#111111", "#7a1f1f", "#1e3a6e", "#c9a440", "#f2efe6"] },
  { chave: "chinelo", rotulo: "Tira do chinelo", materiais: ["Acess_ChineloTira"], amostras: CORES_ACESS },
  { chave: "bone", rotulo: "Boné", materiais: ["Acess_Bone"], amostras: CORES_ACESS },
  { chave: "fita", rotulo: "Fita do chapéu", materiais: ["Acess_Fita"], amostras: ["#151515", "#c62828", "#1e5aa8", "#2e7d32", "#f9a825"] },
];

export const CAMPOS: Record<TipoPersonagem, CampoCor[]> = {
  sapo: [
    { chave: "blusa", rotulo: "Blusa", materiais: ["Sapo_Blusa"], amostras: CORES_ROUPA },
    { chave: "calca", rotulo: "Calça", materiais: ["Sapo_Calca"], amostras: CORES_ROUPA },
    ...COMUNS,
  ],
  pinguim: [
    { chave: "corpo", rotulo: "Penas", materiais: ["Pinguim_Corpo"], amostras: ["#5d6169", "#1b1d22", "#3f4f6b", "#6b4a3a", "#7a7f88", "#2f4a3a"] },
    { chave: "barriga", rotulo: "Barriga", materiais: ["Pinguim_Barriga"], amostras: ["#f3f1ea", "#fff3c4", "#dfe9f5", "#f6d7dc"] },
    { chave: "bico", rotulo: "Bico", materiais: ["Pinguim_Bico"], amostras: ["#f08a24", "#f2c200", "#e05a3a", "#d94f8a"] },
    { chave: "pes", rotulo: "Pés", materiais: ["Pinguim_Pes"], amostras: ["#f0a8b8", "#f08a24", "#f2c200", "#9e9e9e"] },
    ...COMUNS,
  ],
};

export const MATIZES_PELE: [string, number][] = [
  ["Verde", 0], ["Azul", 120], ["Roxo", 175], ["Rosa", -130], ["Vermelho", -95], ["Laranja", -65], ["Amarelo", -40],
];

export function visualPadrao(tipo: TipoPersonagem, nome: string): Visual {
  if (tipo === "sapo") {
    return { tipo, nome, cores: { blusa: "#1b1b1f", calca: "#26262b", taco: "#3b1d12", chinelo: "#1d9b4a", bone: "#1e5aa8", fita: "#151515" },
      matiz: 0, chapeu: "malandro", oculos: false, bigode: false, palito: true, corrente: false, chinelo: true };
  }
  return { tipo, nome, cores: { corpo: "#5d6169", barriga: "#f3f1ea", bico: "#f08a24", pes: "#f0a8b8", taco: "#111111", chinelo: "#f2c200", bone: "#c62828", fita: "#151515" },
    matiz: 0, chapeu: "bone", oculos: true, bigode: false, palito: false, corrente: false, chinelo: false };
}

const ACESSORIOS: Record<string, (v: Visual) => boolean> = {
  Acess_ChapeuMalandro: (v) => v.chapeu === "malandro",
  Acess_Bone: (v) => v.chapeu === "bone",
  Acess_Oculos: (v) => v.oculos,
  Acess_Bigode: (v) => v.bigode,
  Acess_Palito: (v) => v.palito,
  Acess_Corrente: (v) => v.corrente,
  Acess_Chinelo: (v) => v.chinelo,
};

// Gira a cor (matiz) da textura da pele sem perder os detalhes
function comMatiz(mat: THREE.MeshStandardMaterial): { value: number } {
  const u = { value: 0 };
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uMatiz = u;
    sh.fragmentShader =
      "uniform float uMatiz;\n" +
      "vec3 girarMatiz(vec3 c, float a){ const vec3 k = vec3(0.57735); float co = cos(a);" +
      " return c*co + cross(k,c)*sin(a) + k*dot(k,c)*(1.0-co); }\n" +
      sh.fragmentShader.replace(
        "#include <map_fragment>",
        "#include <map_fragment>\n diffuseColor.rgb = max(girarMatiz(diffuseColor.rgb, uMatiz), 0.0);",
      );
  };
  mat.customProgramCacheKey = () => "matiz";
  return u;
}

export class Personagem {
  readonly raiz = new THREE.Group();
  readonly mixer: THREE.AnimationMixer;
  private acoes = new Map<string, THREE.AnimationAction>();
  private atual?: THREE.AnimationAction;
  private materiais = new Map<string, THREE.MeshStandardMaterial>();
  private matizes: { value: number }[] = [];
  private ossoTaco?: THREE.Object3D;
  /** Ponta do taco na pose de mira, no espaço do personagem */
  readonly pontaMira = new THREE.Vector3();
  visual: Visual;

  constructor(gltf: GLTF, visual: Visual) {
    const cena = SkeletonUtils.clone(gltf.scene);
    this.raiz.add(cena);
    this.raiz.name = `Personagem_${visual.nome}`;
    this.visual = visual;
    // materiais próprios desta cópia (dois jogadores podem ser o mesmo bicho)
    const copias = new Map<THREE.Material, THREE.MeshStandardMaterial>();
    cena.traverse((o) => {
      const m = o as THREE.Mesh;
      if ((o as THREE.Bone).isBone && o.name.startsWith("Taco")) this.ossoTaco = o;
      if (!m.isMesh) return;
      m.castShadow = true;
      m.receiveShadow = true;
      m.frustumCulled = false; // a pose sai do volume original
      const troca = (mat: THREE.Material) => {
        let c = copias.get(mat);
        if (!c) {
          c = (mat as THREE.MeshStandardMaterial).clone();
          if (/_Pele_/.test(c.name)) this.matizes.push(comMatiz(c));
          copias.set(mat, c);
          this.materiais.set(c.name, c);
        }
        return c;
      };
      m.material = Array.isArray(m.material) ? m.material.map(troca) : troca(m.material);
    });
    this.mixer = new THREE.AnimationMixer(cena);
    for (const clip of gltf.animations) this.acoes.set(clip.name, this.mixer.clipAction(clip));
    this.calcularPontaMira();
    this.aplicar(visual);
    this.tocar("Parado");
  }

  private calcularPontaMira() {
    const a = this.acoes.get("Mirando");
    if (!a || !this.ossoTaco) return;
    a.play();
    this.mixer.update(0);
    this.raiz.updateMatrixWorld(true);
    this.ossoTaco.getWorldPosition(this.pontaMira);
    this.raiz.worldToLocal(this.pontaMira);
    a.stop();
  }

  aplicar(v: Visual) {
    this.visual = v;
    for (const campo of CAMPOS[v.tipo]) {
      const hex = v.cores[campo.chave];
      if (!hex) continue;
      for (const n of campo.materiais) this.materiais.get(n)?.color.set(hex);
    }
    for (const u of this.matizes) u.value = THREE.MathUtils.degToRad(v.matiz);
    this.raiz.traverse((o) => {
      for (const [prefixo, ativo] of Object.entries(ACESSORIOS)) {
        if (o.name.startsWith(prefixo) && !o.parent?.name.startsWith(prefixo)) o.visible = ativo(v);
      }
    });
  }

  tocar(nome: NomeAnimacao, uma = false, fade = 0.3): Promise<void> {
    const nova = this.acoes.get(nome);
    if (!nova) return Promise.resolve();
    nova.reset();
    nova.enabled = true;
    nova.setEffectiveWeight(1);
    if (uma) {
      nova.setLoop(THREE.LoopOnce, 1);
      nova.clampWhenFinished = true;
    } else {
      nova.setLoop(THREE.LoopRepeat, Infinity);
    }
    nova.play();
    if (this.atual && this.atual !== nova) this.atual.crossFadeTo(nova, fade, false);
    this.atual = nova;
    if (!uma) return Promise.resolve();
    return new Promise((res) => {
      const fim = (e: { action: THREE.AnimationAction }) => {
        if (e.action !== nova) return;
        this.mixer.removeEventListener("finished", fim);
        res();
      };
      this.mixer.addEventListener("finished", fim);
    });
  }

  /** Coloca o personagem mirando: ponta do taco encostada na bola, tacando na direção `dir`. */
  mirar(bola: THREE.Vector3, dir: THREE.Vector3, raioBola: number) {
    const d = dir.clone().setY(0).normalize();
    const giro = Math.atan2(d.x, d.z); // frente do personagem = +Z local
    this.raiz.rotation.set(0, giro, 0);
    const ponta = this.pontaMira.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), giro);
    const alvo = bola.clone().addScaledVector(d, -(raioBola + 0.006));
    this.raiz.position.set(alvo.x - ponta.x, bola.y - this.pontaMira.y, alvo.z - ponta.z);
  }

  esperar(pos: THREE.Vector3, olharPara: THREE.Vector3) {
    this.raiz.position.copy(pos);
    const d = olharPara.clone().sub(pos).setY(0).normalize();
    this.raiz.rotation.set(0, Math.atan2(d.x, d.z), 0);
  }
}
