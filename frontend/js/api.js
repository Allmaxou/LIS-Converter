/** Appels à l'API locale. Toute erreur HTTP devient une Error avec le message du serveur. */

async function request(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let detail = response.statusText;
    try { detail = (await response.json()).detail || detail; } catch (_) { /* corps non JSON */ }
    throw new Error(detail);
  }
  return response;
}

const postJson = (path, body) => request(path, {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
});

export const fetchConfig = async () => (await request("/api/config")).json();

export const convertText = async (text, lab, profile) => (await postJson("/api/format", { text, lab, profile })).json();

export const findReferences = async (text) => (await postJson("/api/reference", { text })).json();

export async function extractPdf(file, readTables) {
  const body = new FormData();
  body.append("file", file);
  return (await request(`/api/extract-pdf?tables=${readTables}`, { method: "POST", body })).json();
}

