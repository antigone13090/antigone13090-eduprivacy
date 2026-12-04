import { useState } from "react";
import { api, type StatsResult } from "./api";
import { Field, PageTitle, Icon } from "./ui";
export type Run = (f: () => Promise<void>) => Promise<void>;
export function Statistics({
  run,
  busy,
  expert,
}: {
  run: Run;
  busy: boolean;
  expert: boolean;
}) {
  const [epsilon, setEpsilon] = useState(1),
    [raw, setRaw] = useState(""),
    [query, setQuery] = useState("mean"),
    [confirmed, setConfirmed] = useState(false),
    [result, setResult] = useState<StatsResult | null>(null);
  async function publish() {
    const lines = raw.trim().split(/\r?\n/);
    if (!raw.trim() || lines.some((l) => !l.trim()))
      throw new Error("Saisissez une ligne complète par élève.");
    const rows = lines.map((l) =>
      l
        .trim()
        .split(/[;\t]/)
        .map((s) => {
          const x = s.trim().replace(",", ".");
          if (!/^\d{1,2}(\.\d+)?$/.test(x) || Number(x) > 20)
            throw new Error(
              "Utilisez des notes de 0 à 20, séparées par un point-virgule.",
            );
          return Number(x);
        }),
    );
    if (rows.some((r) => r.length !== rows[0].length))
      throw new Error("Chaque élève doit avoir le même nombre de périodes.");
    if (query !== "trend" && rows.some((r) => r.length !== 1))
      throw new Error("Saisissez une seule période pour cet indicateur.");
    setResult(
      await (
        await api("stats", {
          rows,
          query,
          confirmed,
          epsilon: expert ? epsilon : 1,
        })
      ).json(),
    );
  }
  return (
    <>
      <PageTitle
        title="Statistiques protégées"
        description="Publiez un indicateur collectif à partir de notes fictives sur 20."
      />
      <form
        className="card"
        onSubmit={(e) => {
          e.preventDefault();
          void run(publish);
        }}
      >
        <Field label="Indicateur">
          <select
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setResult(null);
              setConfirmed(false);
            }}
          >
            <option value="mean">Moyenne de classe</option>
            <option value="histogram">Répartition des notes</option>
            <option value="pass_rate">Taux de réussite</option>
            <option value="trend">Évolution par période</option>
          </select>
        </Field>
        <Field
          label={
            query === "trend"
              ? "Une ligne par élève, périodes séparées par un point-virgule"
              : "Une note par élève, une ligne par note"
          }
        >
          <textarea
            value={raw}
            onChange={(e) => {
              setRaw(e.target.value);
              setResult(null);
              setConfirmed(false);
            }}
            rows={6}
            placeholder={query === "trend" ? "12,5;14\n15;13,5" : "12,5\n15\n9"}
          />
        </Field>
        <p className="hint">
          Effectif public fixe de 10 à 2 000 élèves. Pour l’évolution, saisissez
          2 à 6 périodes pour les mêmes élèves.
        </p>
        {expert && (
          <Field label="Budget ε de cette publication">
            <select
              value={epsilon}
              onChange={(e) => {
                setEpsilon(Number(e.target.value));
                setConfirmed(false);
                setResult(null);
              }}
            >
              {[0.25, 0.5, 1, 2].map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </Field>
        )}
        <p className="hint">
          Les résultats incluent du bruit statistique. Conservez les notes
          officielles pour les décisions individuelles.
        </p>
        <label className="tick">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(e) => setConfirmed(e.target.checked)}
          />
          Je confirme que chaque ligne représente un élève distinct et
          j’autorise la publication sur le budget collectif.
        </label>
        <button
          className="primary"
          disabled={!confirmed || busy || !raw.trim()}
        >
          Publier l’indicateur <Icon id="stats" />
        </button>
      </form>
      {result && (
        <section className="card" aria-live="polite">
          <h2>Résultat protégé</h2>
          {result.query === "histogram" && (
            <figure className="histogram">
              <figcaption>Effectifs perturbés par tranche de notes</figcaption>
              {result.labels.map((label, i) => (
                <div key={label}>
                  <span>{label}</span>
                  <meter
                    min={0}
                    max={Math.max(1, ...result.values)}
                    value={result.values[i]}
                    aria-label={label}
                  />
                  <b>{result.values[i]}</b>
                </div>
              ))}
            </figure>
          )}
          <table>
            <thead>
              <tr>
                <th>Indicateur</th>
                <th>Valeur publiée</th>
              </tr>
            </thead>
            <tbody>
              {result.values.map((v, i) => (
                <tr key={i}>
                  <td>{result.labels[i] || "Valeur"}</td>
                  <td>
                    {v.toLocaleString("fr-FR", { maximumFractionDigits: 2 })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <details>
            <summary>Paramètre de publication</summary>
            <p>
              ε déclaré par le moteur pour cet indicateur : {result.epsilon}.
            </p>
          </details>
        </section>
      )}
    </>
  );
}
