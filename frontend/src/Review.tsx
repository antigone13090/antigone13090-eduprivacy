import { useRef, useState } from "react";
import { api, type DocumentState, type Entity } from "./api";
import type { Run } from "./Statistics";
import { types, modes } from "./constants";
import { Field, Icon } from "./ui";
type Props = {
  doc: DocumentState;
  entities: Entity[];
  setEntities: (x: Entity[]) => void;
  mode: string;
  setMode: (x: string) => void;
  run: Run;
  busy: boolean;
  llm: boolean;
  expert: boolean;
  url: string;
  model: string;
  onPreview: (out: string, validationId: string) => void;
};
export function Review({
  doc,
  entities,
  setEntities,
  mode,
  setMode,
  run,
  busy,
  llm,
  expert,
  url,
  model,
  onPreview,
}: Props) {
  const [epsilon, setEpsilon] = useState(1),
    [reviewed, setReviewed] = useState(false),
    [newType, setNewType] = useState("PERSONNE"),
    [llmConsent, setLlmConsent] = useState(false),
    [dpConsent, setDpConsent] = useState(false),
    [pending, setPending] = useState<Entity[]>([]);
  const editor = useRef<HTMLTextAreaElement>(null),
    chars = Array.from(doc.text);
  const edit = (rows: Entity[]) => {
    setReviewed(false);
    setEntities([...rows].sort((a, b) => a.start - b.start));
  };
  function add(entity: Entity) {
    if (entities.some((e) => entity.start < e.end && entity.end > e.start))
      throw new Error(
        "Ce passage chevauche une détection. Retirez d’abord la détection concernée.",
      );
    edit([...entities, entity]);
  }
  function manual() {
    const t = editor.current!;
    if (t.selectionStart === t.selectionEnd)
      throw new Error("Sélectionnez un passage dans le texte original.");
    add({
      start: Array.from(t.value.slice(0, t.selectionStart)).length,
      end: Array.from(t.value.slice(0, t.selectionEnd)).length,
      type: newType,
      source: "manual",
      confidence: null,
    });
  }
  async function llmCheck() {
    const r = await (await api("llm", { url, model })).json();
    setPending(r.suggestions);
    setReviewed(false);
    if (!r.suggestions.length)
      setLlmMessage("Le modèle n’a proposé aucun passage supplémentaire.");
    else setLlmMessage("Examinez chaque suggestion avant de l’ajouter.");
  }
  const [llmMessage, setLlmMessage] = useState("");
  const preview = async () => {
    if (pending.length) throw new Error("Examinez les suggestions en attente.");
    const r = await (
      await api("preview", {
        document_id: doc.document_id,
        entities,
        mode,
        reviewed,
        epsilon: expert ? epsilon : 1,
        published: mode === "C" && dpConsent,
      })
    ).json();
    onPreview(r.text, r.validation_id);
  };
  return (
    <>
      <section className="card">
        <h2>Vérifier le texte extrait</h2>
        {!!doc.warnings?.length && (
          <div className="notice">
            {doc.warnings.map((w, i) => (
              <p key={i}>{w}</p>
            ))}
          </div>
        )}
        <p className="hint">
          Comparez ce texte au document source. Pour ajouter un oubli,
          sélectionnez ses mots dans le champ ci-dessous.
        </p>
        <textarea
          ref={editor}
          aria-label="Texte original à vérifier"
          className="original"
          readOnly
          value={doc.text}
          rows={7}
        />
        <div className="inline">
          <Field label="Type du passage sélectionné">
            <select
              value={newType}
              onChange={(e) => setNewType(e.target.value)}
            >
              {Object.entries(types).map(([v, n]) => (
                <option key={v} value={v}>
                  {n}
                </option>
              ))}
            </select>
          </Field>
          <button
            className="secondary"
            disabled={busy}
            onClick={() => void run(async () => manual())}
          >
            Ajouter la sélection
          </button>
        </div>
      </section>
      <section className="card">
        <h2>
          Passages à protéger <small>{entities.length}</small>
        </h2>
        {entities.length ? (
          <div className="tablewrap">
            <table>
              <thead>
                <tr>
                  <th>Passage</th>
                  <th>Type</th>
                  <th>Repérage</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {entities.map((e, i) => (
                  <tr key={e.start + "-" + e.end}>
                    <td className="passage">
                      {chars.slice(e.start, e.end).join("")}
                      <small>
                        Caractères {e.start + 1} à {e.end}
                      </small>
                    </td>
                    <td>
                      <select
                        aria-label={"Type du passage " + (i + 1)}
                        value={e.type}
                        onChange={(ev) =>
                          edit(
                            entities.map((v, k) =>
                              k === i ? { ...v, type: ev.target.value } : v,
                            ),
                          )
                        }
                      >
                        {Object.entries(types).map(([v, n]) => (
                          <option value={v} key={v}>
                            {n}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      {e.source || "—"}
                      {typeof e.confidence === "number" && (
                        <small>
                          Confiance du détecteur{" "}
                          {Math.round(e.confidence * 100)} %
                        </small>
                      )}
                    </td>
                    <td>
                      <button
                        className="textbtn"
                        onClick={() => edit(entities.filter((_, k) => k !== i))}
                      >
                        Retirer
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p>Aucun passage détecté. Relisez le texte et ajoutez les oublis.</p>
        )}
        <details>
          <summary>Seconde lecture par l’IA locale</summary>
          {llm ? (
            <>
              <label className="tick">
                <input
                  type="checkbox"
                  checked={llmConsent}
                  onChange={(e) => setLlmConsent(e.target.checked)}
                />
                J’autorise l’envoi du texte original à mon serveur local {url}.
              </label>
              <button
                disabled={busy || !model || !llmConsent}
                onClick={() => void run(llmCheck)}
              >
                Analyser avec {model || "le modèle local"}
              </button>
              <p aria-live="polite">{llmMessage}</p>
              {pending.map((e, i) => (
                <div className="suggestion" key={i}>
                  {chars.slice(e.start, e.end).join("")} ·{" "}
                  {types[e.type] || e.type}{" "}
                  <button
                    onClick={() =>
                      void run(async () => {
                        add(e);
                        setPending(pending.filter((_, j) => i !== j));
                      })
                    }
                  >
                    Ajouter
                  </button>
                  <button
                    onClick={() =>
                      setPending(pending.filter((_, j) => i !== j))
                    }
                  >
                    Ignorer
                  </button>
                </div>
              ))}
            </>
          ) : (
            <p>L’administrateur doit activer cette fonction sur le poste.</p>
          )}
        </details>
      </section>
      <section className="card">
        <h2>Choisir la protection</h2>
        {doc.restricted && (
          <p className="notice">
            Ce dossier requiert le traitement exclusivement local.
          </p>
        )}
        <div className="modes">
          {Object.entries(modes).map(([key, [name, desc]]) => (
            <label
              key={key}
              className={"mode " + (mode === key ? "selected" : "")}
            >
              <input
                type="radio"
                name="mode"
                value={key}
                disabled={doc.restricted && key !== "D"}
                checked={mode === key}
                onChange={() => {
                  setMode(key);
                  setReviewed(false);
                  setDpConsent(false);
                }}
              />
              <span>
                <strong>{name}</strong>
                <small>{desc}</small>
              </span>
            </label>
          ))}
        </div>
        {mode === "C" && expert && (
          <Field label="Budget ε de cette publication">
            <select
              value={epsilon}
              onChange={(e) => {
                setEpsilon(Number(e.target.value));
                setDpConsent(false);
                setReviewed(false);
              }}
            >
              {[0.25, 0.5, 1, 2].map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </Field>
        )}
        {mode === "C" && (
          <label className="tick">
            <input
              type="checkbox"
              checked={dpConsent}
              onChange={(e) => setDpConsent(e.target.checked)}
            />
            J’autorise le calcul et le débit du budget avant l’affichage du
            résultat.
          </label>
        )}
        <label className="tick">
          <input
            type="checkbox"
            checked={reviewed}
            onChange={(e) => setReviewed(e.target.checked)}
          />
          J’ai vérifié le texte extrait, ses passages sensibles et les éléments
          indirectement identifiants.
        </label>
        <button
          className="primary"
          disabled={
            !reviewed ||
            busy ||
            !!pending.length ||
            (mode === "C" && !dpConsent)
          }
          onClick={() => void run(preview)}
        >
          Comparer avant / après <Icon id="arrow" />
        </button>
      </section>
    </>
  );
}
