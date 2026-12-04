import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  api,
  closeSession,
  fileB64,
  type DocumentState,
  type Entity,
} from "./api";
import { Field, FormatSamples, Icon, LinkButton, PageTitle } from "./ui";
import { modes, profiles } from "./constants";
import { Review } from "./Review";
import { Statistics } from "./Statistics";
import "./style.css";
type Page = "home" | "document" | "stats" | "settings" | "docs";
type Stage = "import" | "review" | "compare" | "export";
type Config = {
  llm_enabled: boolean;
  local_export: boolean;
  stats_enabled: boolean;
};
const navigation: [Page, string, string][] = [
  ["home", "Accueil", "home"],
  ["document", "Documents", "file"],
  ["stats", "Statistiques", "stats"],
  ["settings", "IA locale", "server"],
  ["docs", "Guide et paramètres", "book"],
];
const stages: [Stage, string][] = [
  ["import", "Importer"],
  ["review", "Vérifier"],
  ["compare", "Comparer"],
  ["export", "Exporter"],
];
const titles: Record<Stage, [string, string]> = {
  import: [
    "Importer un document",
    "Commencez par un extrait de texte ou un fichier fictif.",
  ],
  review: [
    "Vérifier les détections",
    "Relisez les passages repérés avant de choisir leur protection.",
  ],
  compare: [
    "Comparer avant et après",
    "Vérifiez que le contenu utile est préservé et que toutes les informations sensibles sont traitées.",
  ],
  export: [
    "Exporter le texte validé",
    "Le fichier TXT est reconstruit uniquement à partir du texte protégé.",
  ],
};
function App() {
  const [page, setPage] = useState<Page>("home"),
    [stage, setStage] = useState<Stage>("import"),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [method, setMethod] = useState("paste"),
    [text, setText] = useState(""),
    [file, setFile] = useState<File | null>(null),
    [roster, setRoster] = useState(""),
    [profile, setProfile] = useState("copies"),
    [doc, setDoc] = useState<DocumentState | null>(null),
    [entities, setEntities] = useState<Entity[]>([]),
    [mode, setMode] = useState("A"),
    [preview, setPreview] = useState(""),
    [validationId, setValidationId] = useState(""),
    [accepted, setAccepted] = useState(false),
    [downloaded, setDownloaded] = useState(false),
    [restoreInput, setRestoreInput] = useState(""),
    [restored, setRestored] = useState(""),
    [url, setUrl] = useState("http://127.0.0.1:8092"),
    [model, setModel] = useState("qwen38-35b-abliterated"),
    [config, setConfig] = useState<Config | null>(null),
    [expert, setExpert] = useState(false);
  const lock = useRef(false),
    main = useRef<HTMLElement>(null);
  async function run(fn: () => Promise<void>) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Le traitement a échoué.");
    } finally {
      setBusy(false);
      lock.current = false;
    }
  }
  useEffect(() => {
    void run(async () =>
      setConfig(await (await api("config", undefined, "GET")).json()),
    );
  }, []);
  useEffect(() => {
    main.current?.focus();
    window.scrollTo(0, 0);
  }, [page, stage]);
  const go = (p: Page) => {
    setError("");
    setPage(p);
  };
  const navigate = (s: Stage) => {
    setStage(s);
    go("document");
  };
  async function load() {
    const payload: Record<string, unknown> = {
      profile,
      roster: roster
        .split(/\r?\n/)
        .map((s) => s.trim())
        .filter(Boolean),
    };
    if (method === "paste") payload.text = text;
    else if (file) {
      if (file.size > 8 * 1024 * 1024)
        throw new Error(
          "Le fichier dépasse la limite de 8 Mio de l’interface.",
        );
      payload.filename = file.name;
      payload.content = await fileB64(file);
    } else throw new Error("Sélectionnez un fichier.");
    const data: DocumentState = await (await api("import", payload)).json();
    setDoc(data);
    setEntities(data.entities);
    setMode(data.mode);
    setPreview("");
    setAccepted(false);
    setDownloaded(false);
    setRestoreInput("");
    setRestored("");
    navigate("review");
  }
  async function exportFile() {
    if (!accepted) return;
    const response = await api("export", {
      validation_id: validationId,
      confirmed: accepted,
    });
    const blob = await response.blob();
    const link = document.createElement("a");
    const blobUrl = URL.createObjectURL(blob);
    link.href = blobUrl;
    link.download = "document-protege.txt";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 5000);
    setDownloaded(true);
  }
  async function reset() {
    await closeSession();
    window.location.reload();
  }
  const start = (p: Page) => {
    go(p);
  };
  return (
    <div className="shell">
      <aside>
        <div className="brand">
          <img src="/shield.svg" alt="" width="40" height="40" />
          EduPrivacy
        </div>
        <nav aria-label="Navigation principale">
          {navigation.map(([p, label, icon]) => (
            <button
              disabled={busy}
              className={p === page ? "active" : ""}
              aria-current={p === page ? "page" : undefined}
              key={p}
              onClick={() => go(p)}
            >
              <Icon id={icon} />
              <span>{label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <button
            disabled={busy}
            onClick={() => {
              if (
                window.confirm(
                  "Effacer les documents et les correspondances temporaires de cette session ? Le budget persistant est conservé.",
                )
              )
                void run(reset);
            }}
          >
            <Icon id="exit" />
            Fermer la session
          </button>
        </div>
      </aside>
      <div className="workspace">
        <header className="top">
          <span>Atelier de confidentialité</span>
          <span className="local">
            <i />
            Traitement local
          </span>
        </header>
        <main ref={main} tabIndex={-1} aria-busy={busy}>
          {error && (
            <div role="alert" className="error">
              {error}
            </div>
          )}
          {busy && (
            <div role="status" className="working">
              Traitement en cours…
            </div>
          )}
          {page === "home" && (
            <>
              <PageTitle
                title="Espace de travail"
                description="Protégez les informations personnelles de vos documents scolaires sur ce poste."
              />
              <section className="hero">
                <div>
                  <div className="hero-icon">
                    <Icon id="file" />
                  </div>
                  <h2>Protéger un document</h2>
                  <p>
                    Importez un document, vérifiez les passages identifiants
                    puis exportez une version protégée.
                  </p>
                  <LinkButton onClick={() => start("document")}>
                    {doc ? "Reprendre le document" : "Ouvrir l’atelier"}
                  </LinkButton>
                </div>
                <FormatSamples />
              </section>
              <div className="homegrid">
                <button onClick={() => go("stats")} className="tile">
                  <span className="tile-icon">
                    <Icon id="stats" />
                  </span>
                  <strong>Statistiques protégées</strong>
                  <span>
                    Produire une moyenne, un taux ou une répartition à partir de
                    notes fictives.
                  </span>
                  <Icon id="arrow" />
                </button>
                <button onClick={() => go("docs")} className="tile">
                  <span className="tile-icon">
                    <Icon id="book" />
                  </span>
                  <strong>Guide d’utilisation</strong>
                  <span>
                    Choisir une protection et comprendre les limites de chaque
                    mode.
                  </span>
                  <Icon id="arrow" />
                </button>
              </div>
              <div className="footnotice">
                <Icon id="shield" />
                <p>
                  Version d’évaluation. Utilisez des documents fictifs jusqu’à
                  la validation du dispositif par votre établissement.
                </p>
              </div>
            </>
          )}
          {page === "document" && (
            <>
              <div className="steps" aria-label="Étapes du traitement">
                {stages.map(([s, label], i) => (
                  <span
                    key={s}
                    aria-current={stage === s ? "step" : undefined}
                    className={stage === s ? "current" : ""}
                  >
                    {i + 1}. {label}
                  </span>
                ))}
              </div>
              <PageTitle
                title={titles[stage][0]}
                description={titles[stage][1]}
              />
              {stage === "import" && (
                <form
                  className="card"
                  onSubmit={(e) => {
                    e.preventDefault();
                    void run(load);
                  }}
                >
                  <Field label="Profil de traitement">
                    <select
                      value={profile}
                      onChange={(e) => setProfile(e.target.value)}
                    >
                      {Object.entries(profiles).map(([v, n]) => (
                        <option key={v} value={v}>
                          {n}
                        </option>
                      ))}
                    </select>
                  </Field>
                  <div className="tabs">
                    <button
                      className={method === "paste" ? "on" : ""}
                      type="button"
                      aria-pressed={method === "paste"}
                      onClick={() => setMethod("paste")}
                    >
                      Coller du texte
                    </button>
                    <button
                      className={method === "file" ? "on" : ""}
                      type="button"
                      aria-pressed={method === "file"}
                      onClick={() => setMethod("file")}
                    >
                      Choisir un fichier
                    </button>
                  </div>
                  {method === "paste" ? (
                    <Field label="Texte à protéger">
                      <textarea
                        rows={7}
                        placeholder="Collez ici le contenu fictif d’une copie, d’un bulletin ou d’un courrier…"
                        value={text}
                        onChange={(e) => setText(e.target.value)}
                      />
                    </Field>
                  ) : (
                    <div className="filebox">
                      <Icon id="upload" size={27} />
                      <Field label="Document à analyser">
                        <input
                          type="file"
                          accept=".txt,.csv,.xlsx,.docx,.pdf,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp"
                          onChange={(e) => setFile(e.target.files?.[0] || null)}
                        />
                      </Field>
                      <p className="hint">
                        TXT, CSV, XLSX, DOCX, PDF ou image. L’OCR fonctionne sur
                        ce poste.
                      </p>
                    </div>
                  )}
                  <details>
                    <summary>Ajouter une liste locale d’élèves</summary>
                    <Field label="Un nom complet par ligne">
                      <textarea
                        rows={3}
                        value={roster}
                        onChange={(e) => setRoster(e.target.value)}
                      />
                    </Field>
                    <Field label="Charger une liste TXT UTF-8">
                      <input
                        type="file"
                        accept=".txt"
                        onChange={(e) => {
                          const f = e.target.files?.[0];
                          if (f)
                            void run(async () => {
                              if (f.size > 100000)
                                throw new Error(
                                  "Liste trop volumineuse (100 Ko maximum).",
                                );
                              setRoster(await f.text());
                            });
                        }}
                      />
                    </Field>
                  </details>
                  <button
                    className="primary"
                    disabled={
                      busy || (method === "paste" ? !text.trim() : !file)
                    }
                  >
                    Détecter les passages <Icon id="arrow" />
                  </button>
                </form>
              )}
              {stage === "review" && doc && (
                <>
                  <Review
                    doc={doc}
                    entities={entities}
                    setEntities={(rows) => {
                      setEntities(rows);
                      if (
                        rows.some((e) =>
                          [
                            "MEDICAL",
                            "FAMILLE",
                            "DISCIPLINE",
                            "ADMINISTRATIF",
                            "INDIRECT",
                          ].includes(e.type),
                        )
                      ) {
                        setDoc({ ...doc, restricted: true });
                        setMode("D");
                      }
                    }}
                    mode={mode}
                    setMode={setMode}
                    run={run}
                    busy={busy}
                    expert={expert}
                    llm={!!config?.llm_enabled}
                    url={url}
                    model={model}
                    onPreview={(s, id) => {
                      setValidationId(id);
                      setPreview(s);
                      setAccepted(false);
                      setDownloaded(false);
                      setRestored("");
                      navigate("compare");
                    }}
                  />
                  <button
                    className="textbtn"
                    disabled={busy}
                    onClick={() => navigate("import")}
                  >
                    Retour à l’importation
                  </button>
                </>
              )}
              {stage === "compare" && doc && (
                <>
                  <div className="compare">
                    <section className="card">
                      <h2>Original</h2>
                      <pre>{doc.text}</pre>
                    </section>
                    <section className="card protected">
                      <h2>Texte protégé</h2>
                      <pre>{preview}</pre>
                    </section>
                  </div>
                  <section className="card">
                    <p>
                      Protection choisie : <strong>{modes[mode]?.[0]}</strong>
                    </p>
                    <label className="tick">
                      <input
                        type="checkbox"
                        checked={accepted}
                        onChange={(e) => setAccepted(e.target.checked)}
                      />
                      J’ai relu la version protégée et validé son contenu pour
                      l’usage prévu.
                    </label>
                    <div className="actions">
                      <button
                        className="primary"
                        disabled={!accepted || !config?.local_export}
                        onClick={() => navigate("export")}
                      >
                        Préparer l’export <Icon id="arrow" />
                      </button>
                      <button
                        className="secondary"
                        onClick={() => navigate("review")}
                      >
                        Corriger les passages
                      </button>
                    </div>
                    {config && !config.local_export && (
                      <p>L’administrateur a désactivé l’export local.</p>
                    )}
                  </section>
                </>
              )}
              {stage === "export" && (
                <section className="card">
                  <h2>Document texte (.txt)</h2>
                  <p>
                    Le fichier contient le texte protégé validé. Enregistrez-le
                    dans un emplacement adapté à sa sensibilité.
                  </p>
                  <button
                    className="primary"
                    disabled={busy || !accepted}
                    onClick={() => void run(exportFile)}
                  >
                    Télécharger le TXT <Icon id="download" />
                  </button>
                  {downloaded && (
                    <p role="status">Le téléchargement a été lancé.</p>
                  )}
                  {mode === "B" && (
                    <details>
                      <summary>Restaurer localement les pseudonymes</summary>
                      <Field label="Texte contenant les références à restaurer">
                        <textarea
                          rows={4}
                          value={restoreInput}
                          onChange={(e) => {
                            setRestoreInput(e.target.value);
                            setRestored("");
                          }}
                        />
                      </Field>
                      <button
                        disabled={busy || !restoreInput}
                        onClick={() =>
                          void run(async () =>
                            setRestored(
                              (
                                await (
                                  await api("restore", { text: restoreInput })
                                ).json()
                              ).text,
                            ),
                          )
                        }
                      >
                        Restaurer sur ce poste
                      </button>
                      {restored && <pre>{restored}</pre>}
                    </details>
                  )}
                  <div className="actions">
                    <button
                      className="textbtn"
                      onClick={() => navigate("compare")}
                    >
                      Revoir la comparaison
                    </button>
                    <button
                      className="textbtn"
                      onClick={() => {
                        setText("");
                        setFile(null);
                        navigate("import");
                      }}
                    >
                      Importer un autre document
                    </button>
                  </div>
                </section>
              )}
            </>
          )}
          {page === "stats" && (
            <Statistics
              expert={expert}
              run={run}
              busy={busy || config?.stats_enabled === false}
            />
          )}
          {page === "settings" && (
            <>
              <PageTitle
                title="Intelligence artificielle locale"
                description="Configurez une seconde lecture facultative des passages sensibles."
              />
              <section className="card">
                <h2>Serveur sur ce poste</h2>
                <p className="notice">
                  {config?.llm_enabled
                    ? "L’administrateur autorise l’analyse locale."
                    : "La seconde lecture par IA est désactivée par la politique du serveur."}
                </p>
                <Field label="URL du serveur local">
                  <input
                    type="url"
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                  />
                </Field>
                <Field label="Nom du modèle chargé">
                  <input
                    value={model}
                    onChange={(e) => setModel(e.target.value)}
                  />
                </Field>
                <p className="hint">
                  llama.cpp et Ollama sont pris en charge via leur interface
                  compatible OpenAI. Ces paramètres restent en mémoire dans cet
                  onglet. Lancez l’analyse depuis l’étape de vérification.
                </p>
              </section>
            </>
          )}
          {page === "docs" && (
            <>
              <PageTitle
                title="Guide et paramètres"
                description="Repères pour les enseignants et le référent numérique."
              />
              <section className="card">
                <h2>Choisir un mode</h2>
                {Object.entries(modes).map(([k, [n, d]]) => (
                  <div key={k} className="guide">
                    <strong>
                      {k} · {n}
                    </strong>
                    <p>{d}</p>
                  </div>
                ))}
              </section>
              <section className="card">
                <h2>Avant chaque export</h2>
                <p>
                  Comparez le texte extrait à l’original, vérifiez les tableaux
                  et les pages numérisées, puis ajoutez manuellement les
                  passages oubliés. Une combinaison de détails peut suffire à
                  reconnaître un élève.
                </p>
                <p>
                  Un échec de lecture bloque l’importation. Préparez une copie
                  simplifiée et relisez-la avant de recommencer. Gardez les
                  résultats sur le poste conformément aux règles de
                  l’établissement.
                </p>
                <p>
                  Fermer la session efface les documents et les correspondances
                  temporaires. Le registre de budget de confidentialité est
                  persistant.
                </p>
              </section>
              <section className="card">
                <h2>Paramètres de lecture</h2>
                <label className="tick">
                  <input
                    type="checkbox"
                    checked={expert}
                    onChange={(e) => setExpert(e.target.checked)}
                  />
                  Afficher les explications expertes et les réglages de budget
                </label>
                {expert && (
                  <div>
                    <h3>Budget et composition</h3>
                    <p>
                      Les publications de statistiques utilisent une liste
                      d’élèves de taille publique fixe, une ligne par élève et
                      des notes bornées entre 0 et 20. Les dépenses ε
                      s’additionnent sur l’installation.
                    </p>
                    <p>
                      La perturbation locale en mode C porte uniquement sur les
                      attributs gérés par le moteur. La détection et le texte
                      libre ne bénéficient pas d’une garantie de confidentialité
                      différentielle pour le document entier.
                    </p>
                  </div>
                )}
              </section>
            </>
          )}
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
