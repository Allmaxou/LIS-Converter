/** Références vers les éléments de la page (un seul endroit où lister les identifiants). */
import { $ } from "./dom.js";

export const el = {
  // source
  lab: $("#lab"), profile: $("#profile"), input: $("#input"), tables: $("#tables"),
  drop: $("#drop"), file: $("#file"), convert: $("#convert"), clear: $("#clear"), inStatus: $("#inStatus"),
  // référence
  refNum: $("#refNum"), refSuffix: $("#refSuffix"), refPick: $("#refPick"), refNote: $("#refNote"),
  refStatus: $("#refStatus"), copyRef: $("#copyRef"), copyRefFull: $("#copyRefFull"),
  // éditeur
  output: $("#output"), backdrop: $("#backdrop"), gutter: $("#gutter"), ruler: $("#ruler"), limit: $("#limit"),
  // messages et aides
  alerts: $("#alerts"), warnings: $("#warnings"),
  changes: $("#changes"), changesSummary: $("#changesSum"), changesBody: $("#changesBody"),
  blocks: $("#blocks"), blockButtons: $("#blockBtns"), blockNext: $("#blockNext"),
  // actions
  copy: $("#copy"), outStatus: $("#outStatus"), themeBtn: $("#themeBtn"), appVersion: $("#appVersion"),
};
