import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.AgXToneMapping;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b0b0d);

const camera = new THREE.PerspectiveCamera(55, window.innerWidth / window.innerHeight, 0.05, 50);
camera.position.set(-2.6, 1.9, 2.4);

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0.8, 0); // centro do pano da mesa
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.49;
controls.minDistance = 0.6;
controls.maxDistance = 6;

// Luz ambiente fraca: o boteco é escuro, a mesa é o foco
scene.add(new THREE.HemisphereLight(0xfff1d6, 0x2a1d14, 0.35));

function luzPontual(cor: number, intensidade: number, alcance: number, sombra: boolean) {
  const l = new THREE.PointLight(cor, intensidade, alcance, 2);
  l.castShadow = sombra;
  l.shadow.mapSize.set(1024, 1024);
  l.shadow.bias = -0.002;
  return l;
}

// Coordenadas: o glTF converte Z-up do Blender para Y-up do Three.js automaticamente.
const LUZES: Record<string, () => THREE.Light> = {
  MARCA_LuzMesa: () => {
    const l = new THREE.SpotLight(0xffe2b0, 18, 6, Math.PI / 2.6, 0.6, 2);
    l.castShadow = true;
    l.shadow.mapSize.set(2048, 2048);
    l.shadow.bias = -0.0005;
    return l;
  },
  MARCA_LuzSalao: () => luzPontual(0xdff0ff, 6, 9, false),
  MARCA_LuzBalcao: () => luzPontual(0xffd9a0, 5, 7, false),
};

new GLTFLoader().load(
  `${import.meta.env.BASE_URL}models/boteco_greybox.glb`,
  (gltf) => {
    const boteco = gltf.scene;
    boteco.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        obj.castShadow = !/^(Teto|Piso|Luminaria)/.test(obj.name);
        obj.receiveShadow = true;
      }
      const criar = LUZES[obj.name];
      if (criar) {
        const luz = criar();
        obj.getWorldPosition(luz.position);
        scene.add(luz);
        if (luz instanceof THREE.SpotLight) {
          luz.target.position.set(luz.position.x, 0, luz.position.z);
          scene.add(luz.target);
        }
      }
      if (obj.name === "MARCA_Camera") obj.getWorldPosition(camera.position);
    });
    scene.add(boteco);
    document.getElementById("carregando")?.remove();
  },
  undefined,
  (erro) => {
    const el = document.getElementById("carregando");
    if (el) el.textContent = "Não deu pra abrir o boteco: " + String(erro);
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
