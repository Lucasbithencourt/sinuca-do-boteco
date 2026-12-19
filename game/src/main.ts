import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/examples/jsm/loaders/DRACOLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

const BASE = import.meta.env.BASE_URL;

// --- Renderizador -----------------------------------------------------------
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 1.0;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x05060a);

// Reflexos suaves (verniz da mesa, bolas, porcelanato, inox)
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.35;

const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.03, 60);
camera.position.set(-2.4, 1.75, 2.2);

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0.8, 0); // centro do pano
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.495;
controls.minDistance = 0.4;
controls.maxDistance = 5.5;

// --- Luzes ------------------------------------------------------------------
// Ambiente fraco: o salão é iluminado pelas fluorescentes, a mesa pela luminária.
scene.add(new THREE.HemisphereLight(0xe8f0ff, 0x3a2a1e, 0.25));

function luzMesa(): THREE.SpotLight {
  const l = new THREE.SpotLight(0xffd9a6, 14, 5, Math.PI / 2.4, 0.55, 1.6);
  l.castShadow = true;
  l.shadow.mapSize.set(2048, 2048);
  l.shadow.bias = -0.0004;
  l.shadow.normalBias = 0.01;
  return l;
}

function luzFluorescente(): THREE.PointLight {
  return new THREE.PointLight(0xe9f3ff, 4.5, 7, 1.6);
}

// Coordenadas: o glTF converte Z-up do Blender para Y-up do Three.js.
function posicionarLuzes(cena: THREE.Object3D) {
  cena.traverse((obj) => {
    const pos = new THREE.Vector3();
    obj.getWorldPosition(pos);
    if (obj.name === "MARCA_LuzMesa") {
      const l = luzMesa();
      l.position.copy(pos);
      l.target.position.set(pos.x, 0, pos.z);
      scene.add(l, l.target);
    } else if (obj.name.startsWith("MARCA_Fluor_")) {
      const l = luzFluorescente();
      l.position.copy(pos);
      scene.add(l);
    } else if (obj.name === "MARCA_Rua") {
      const l = new THREE.PointLight(0xffb35a, 3, 6, 1.5);
      l.position.copy(pos);
      scene.add(l);
    } else if (obj.name === "MARCA_Camera") {
      camera.position.copy(pos);
    }
  });
}

// --- Carregar o boteco feito no Blender -------------------------------------
const draco = new DRACOLoader().setDecoderPath(`${BASE}draco/`);
const loader = new GLTFLoader().setDRACOLoader(draco);
const aviso = document.getElementById("carregando");

loader.load(
  `${BASE}models/boteco.glb`,
  (gltf) => {
    const boteco = gltf.scene;
    boteco.traverse((obj) => {
      const malha = obj as THREE.Mesh;
      if (!malha.isMesh) return;
      // Só o que está perto da mesa projeta sombra (desempenho)
      const nome = malha.name;
      malha.receiveShadow = true;
      malha.castShadow = /^(Mesa_|Bola_|Taco_Mesa|Giz)/.test(nome);
      const mats = Array.isArray(malha.material) ? malha.material : [malha.material];
      for (const m of mats) {
        const std = m as THREE.MeshStandardMaterial;
        if (std.transparent) std.depthWrite = false; // vidros não escondem o que está atrás
        if (std.map) std.map.anisotropy = renderer.capabilities.getMaxAnisotropy();
      }
    });
    posicionarLuzes(boteco);
    scene.add(boteco);
    aviso?.remove();
  },
  (ev) => {
    if (aviso && ev.total) aviso.textContent = `Abrindo o boteco… ${Math.round((ev.loaded / ev.total) * 100)}%`;
  },
  (erro) => {
    if (aviso) aviso.textContent = "Não deu pra abrir o boteco: " + String(erro);
  },
);

window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

renderer.setAnimationLoop(() => {
  controls.update();
  renderer.render(scene, camera);
});
