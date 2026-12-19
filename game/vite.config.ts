import { defineConfig } from "vite";

// No GitHub Pages o jogo fica em /sinuca-do-boteco/
export default defineConfig(({ command }) => ({
  base: command === "build" ? "/sinuca-do-boteco/" : "/",
}));
