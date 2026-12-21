/** État partagé de l'application. */
import { el } from "./elements.js";

export const state = {
  config: null,                 // réponse de /api/config
  outputDirty: false,           // la sortie a été modifiée à la main depuis la dernière conversion
  expectedNumbers: null,        // nombres attendus renvoyés par /api/format ; null = pas de contrôle
  copiedBlocks: new Map(),      // index de bloc -> texte copié
  charWidth: 8.4,               // largeur mesurée d'un caractère monospace (px)
};

export const currentProfile = () => state.config?.profiles.find((profile) => profile.id === el.profile.value);
