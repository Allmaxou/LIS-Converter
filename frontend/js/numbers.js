/** Contrôle d'intégrité des nombres (logique pure). */

/** Doit rester identique à _NUMBER dans backend/app/core/numbers.py. */
const NUMBER_PATTERN = /[0-9]+(?:[.,][0-9]+)*/g;

export const extractNumbers = (text) => text.match(NUMBER_PATTERN) || [];

const countByValue = (values) => {
  const counts = new Map();
  values.forEach((value) => counts.set(value, (counts.get(value) || 0) + 1));
  return counts;
};

/** missing : attendus mais absents ; extra : présents mais non attendus (ajoutés ou modifiés). */
export function diffNumbers(expected, actual) {
  const expectedCount = countByValue(expected), actualCount = countByValue(actual);
  const missing = [], extra = [];
  expectedCount.forEach((n, value) => { for (let i = n - (actualCount.get(value) || 0); i > 0; i--) missing.push(value); });
  actualCount.forEach((n, value) => { for (let i = n - (expectedCount.get(value) || 0); i > 0; i--) extra.push(value); });
  return { missing, extra };
}

export function describeNumberProblems({ missing, extra }) {
  const list = (items) => items.slice(0, 12).join(" · ") + (items.length > 12 ? ` … (+${items.length - 12})` : "");
  const problems = [];
  if (missing.length) problems.push({ level: "error", message: `Nombres absents de la sortie : ${list(missing)}` });
  if (extra.length) problems.push({ level: "warn", message: `Nombres ajoutés ou modifiés : ${list(extra)}` });
  return problems;
}
