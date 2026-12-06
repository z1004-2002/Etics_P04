// Client API unique (M18) : tous les écrans passent par ici, jamais par un `fetch` direct.
// Aucune logique métier ici : pas de seuil, pas de calcul, seulement des appels HTTP typés
// d'après docs/openapi.json. URL de base configurable via window.ETICS_API_BASE (même origine
// par défaut, donc sans CORS).
(function () {
  const API_BASE = window.ETICS_API_BASE || "/api/v1";

  function query(params) {
    const usp = new URLSearchParams();
    for (const [key, value] of Object.entries(params || {})) {
      if (value !== undefined && value !== null && value !== "") usp.set(key, value);
    }
    const s = usp.toString();
    return s ? "?" + s : "";
  }

  async function request(path, options) {
    const response = await fetch(API_BASE + path, options);
    let body = null;
    try {
      body = await response.json();
    } catch (e) {
      /* réponse non-JSON (ex. CSV) : laissée à l'appelant */
    }
    if (!response.ok) {
      const message = body && body.error ? body.error.message : "Erreur " + response.status;
      throw new Error(message);
    }
    return body;
  }

  function postJson(path, body) {
    return request(path, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(body),
    });
  }

  window.EticsApi = {
    base: API_BASE,
    health: () => request("/health"),

    listDocuments: (params) => request("/documents" + query(params)),
    documentsExportCsvUrl: (params) => API_BASE + "/documents/export.csv" + query(params),
    getDocument: (id) => request("/documents/" + id),
    getClauses: (id, source) => request("/documents/" + id + "/clauses" + query({source})),
    getVerdict: (id) => request("/documents/" + id + "/verdict"),
    reviewClause: (clauseId, body) => postJson("/clauses/" + clauseId + "/review", body),

    listDisagreements: (params) => request("/disagreements" + query(params)),
    disagreementsExportCsvUrl: (params) => API_BASE + "/disagreements/export.csv" + query(params),

    getMetrics: (params) => request("/metrics" + query(params)),

    chat: (body) => postJson("/chat", body),

    importDocument: (filename, content, params) =>
      request("/documents" + query({filename, ...params}), {method: "POST", body: content}),
  };
})();
