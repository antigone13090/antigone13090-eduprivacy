export type Entity = {
  start: number;
  end: number;
  type: string;
  source?: string;
  confidence?: number | null;
};
export type DocumentState = {
  document_id: string;
  text: string;
  entities: Entity[];
  warnings: string[];
  mode: string;
  restricted: boolean;
};
export type StatsResult = {
  query: string;
  values: number[];
  labels: string[];
  epsilon: number;
};
let session: Promise<string> | null = null;
async function decode(r: Response) {
  if (!r.ok) {
    const data = await r.json().catch(() => ({}));
    if (r.status === 401 || r.status === 403)
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : "Session refusée. Ouvrez une nouvelle session.",
      );
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "La requête a échoué. Vérifiez les données saisies.",
    );
  }
  return r;
}
export async function api(
  path: string,
  body: unknown = {},
  method = "POST",
): Promise<Response> {
  if (!session) {
    session = fetch("/api/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
      cache: "no-store",
    })
      .then(decode)
      .then((r) => r.json())
      .then((data) => data.token)
      .catch((e) => {
        session = null;
        throw e;
      });
  }
  const token = await session;
  const r = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json", "X-Session": token },
    body:
      method === "DELETE" || method === "GET"
        ? undefined
        : JSON.stringify(body),
    cache: "no-store",
  });
  return decode(r);
}
export async function closeSession() {
  if (session) await api("session", undefined, "DELETE");
  session = null;
}
export async function fileB64(file: File) {
  return new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("Le fichier ne peut pas être lu."));
    reader.onload = () => resolve(String(reader.result).split(",")[1]);
    reader.readAsDataURL(file);
  });
}
