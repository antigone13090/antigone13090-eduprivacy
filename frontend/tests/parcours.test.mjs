import test from "node:test";
import assert from "node:assert/strict";
import { spawn, execFileSync } from "node:child_process";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createServer } from "node:net";
import { once } from "node:events";
import { chromium } from "playwright";

const project = fileURLToPath(new URL("../../", import.meta.url));
const python =
  process.env.EDUPRIVACY_TEST_PYTHON ||
  resolve(
    project,
    process.platform === "win32"
      ? ".venv/Scripts/python.exe"
      : ".venv/bin/python",
  );
test(
  "parcours réel de l’enseignant sur serveur et budget de test isolés",
  { timeout: 120_000 },
  async (t) => {
    const state = await mkdtemp(join(tmpdir(), "eduprivacy-e2e-"));
    const probe = createServer();
    probe.listen(0, "127.0.0.1");
    await once(probe, "listening");
    const port = probe.address().port;
    await new Promise((resolve) => probe.close(resolve));
    const origin = "http://127.0.0.1:" + port;
    const env = {
      ...process.env,
      EDU_PRIVACY_STATE: state,
      EDUPRIVACY_ALLOW_LLM: "0",
      EDUPRIVACY_LOCAL_EXPORT: "1",
      EDUPRIVACY_STATS: "1",
    };
    execFileSync(python, ["-m", "backend.privacy", "--init", state], {
      cwd: project,
      env,
    });
    const server = spawn(
      python,
      [
        "-m",
        "uvicorn",
        "backend.app:app",
        "--host",
        "127.0.0.1",
        "--port",
        String(port),
      ],
      { cwd: project, env, stdio: "ignore" },
    );
    let browser;
    try {
      let ready = false;
      for (let i = 0; i < 80; i++) {
        try {
          ready = (await fetch(origin)).ok;
        } catch {}
        if (ready) break;
        await new Promise((r) => setTimeout(r, 150));
      }
      assert.ok(ready, "Le serveur local doit répondre.");
      browser = await chromium.launch({
        executablePath: process.env.CHROMIUM_PATH || undefined,
      });
      const p = await browser.newPage({
        viewport: { width: 1250, height: 850 },
      });
      p.setDefaultTimeout(7500);
      const external = new Set(),
        errors = [];
      p.on("request", (r) => {
        if (/^https?:/.test(r.url()) && new URL(r.url()).origin !== origin)
          external.add(r.url());
      });
      p.on("pageerror", (e) => errors.push(String(e)));
      await p.goto(origin);
      await t.test(
        "importation, détection, correction Unicode, pseudonymes, export et restauration",
        async () => {
          await p.getByRole("button", { name: "Ouvrir l’atelier" }).click();
          await p.getByRole("button", { name: "Choisir un fichier" }).click();
          const original =
            "🧪 Élève : Léa Falun\nSurnom : bleuet\nNote : 17/20\nCourriel : test@example.org";
          await p.getByLabel("Document à analyser").setInputFiles({
            name: "copie-fictive.txt",
            mimeType: "text/plain",
            buffer: Buffer.from(original),
          });
          await p.getByText("Ajouter une liste locale d’élèves").click();
          await p.getByLabel("Un nom complet par ligne").fill("Léa Falun");
          await p
            .getByRole("button", { name: "Détecter les passages" })
            .click();
          const field = p.getByLabel("Texte original à vérifier");
          await field.waitFor();
          await field.evaluate((el) => {
            el.focus();
            let i = el.value.indexOf("bleuet");
            el.setSelectionRange(i, i + 6);
          });
          await p
            .getByLabel("Type du passage sélectionné")
            .selectOption("PERSONNE");
          await p.getByRole("button", { name: "Ajouter la sélection" }).click();
          await p.getByRole("radio", { name: /Pseudonymisation/ }).check();
          await p.getByLabel(/J’ai vérifié le texte/).check();
          await p.getByRole("button", { name: "Comparer avant" }).click();
          const protectedText = await p.locator(".protected pre").innerText();
          assert.match(protectedText, /17\/20/);
          assert.match(protectedText, /ELEVE_\d+/);
          for (const value of ["Léa Falun", "bleuet", "test@example.org"])
            assert.ok(!protectedText.includes(value));
          await p.getByLabel(/J’ai relu la version/).check();
          await p.getByRole("button", { name: "Préparer l’export" }).click();
          const download = p.waitForEvent("download");
          await p.getByRole("button", { name: "Télécharger le TXT" }).click();
          assert.equal(
            await readFile(await (await download).path(), "utf8"),
            protectedText,
          );
          await p.getByText("Restaurer localement les pseudonymes").click();
          await p
            .getByLabel("Texte contenant les références")
            .fill(protectedText);
          await p
            .getByRole("button", { name: "Restaurer sur ce poste" })
            .click();
          await p.locator("details pre").waitFor();
          assert.equal(await p.locator("details pre").innerText(), original);
        },
      );
      await t.test("statistique collective sur dix élèves", async () => {
        await p
          .getByRole("button", { name: "Statistiques", exact: true })
          .click();
        await p
          .getByLabel(/Une note par élève/)
          .fill("12\n14\n14\n15\n13\n14\n12\n11\n15\n14");
        await p.getByLabel(/chaque ligne représente/).check();
        await p.getByRole("button", { name: "Publier l’indicateur" }).click();
        await p.getByRole("heading", { name: "Résultat protégé" }).waitFor();
        assert.ok(
          Number.isFinite(
            Number(
              (await p.locator("tbody td").last().innerText()).replace(
                ",",
                ".",
              ),
            ),
          ),
        );
      });
      await t.test(
        "navigation mobile, guide expert, aucune requête hors origine",
        async () => {
          await p.setViewportSize({ width: 390, height: 844 });
          await p.getByRole("button", { name: "Guide et paramètres" }).click();
          await p.getByLabel(/Afficher les explications expertes/).check();
          await p
            .getByRole("heading", { name: "Budget et composition" })
            .waitFor();
          assert.equal(
            await p.evaluate(
              () => document.documentElement.scrollWidth <= window.innerWidth,
            ),
            true,
          );
          assert.deepEqual([...external], []);
          assert.deepEqual(errors, []);
        },
      );
    } finally {
      await browser?.close();
      if (server.exitCode === null) {
        const exited = once(server, "exit");
        server.kill();
        await exited;
      }
      await rm(state, { recursive: true, force: true });
    }
  },
);
