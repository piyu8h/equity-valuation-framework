# Stage 7 - Installation and deployment

Version 1.0 · Equity Valuation Intelligence Framework

There are two ways to run the app:

| Option | Best for | Cost | Data leaves your computer? |
|---|---|---|---|
| **A. On your own PC** (`setup_windows.bat` + `run_app.bat`) | Studying, real company analysis | Free | **No** |
| **B. Online on Streamlit Community Cloud** | Using it from any device, sharing with a study group | Free | Yes: case data is processed in Streamlit's cloud while you use the app |

Option A is described in the `README.md`. This document covers Option B.

---

## B1. Before you start: what goes online

When you use an online copy, everything you type is processed on Streamlit's servers (Snowflake Inc.) for as long as
your browser session lasts. The app itself still stores nothing: no database, no files, nothing written to disk.
Each visitor, and each browser tab, gets a separate empty case. The automated tests check that no data crosses
between cases.

**Recommendation:** use the online copy for practice cases and public information. Do not enter confidential or
non-public information.

## B2. What you need

- A free **GitHub** account (github.com), which stores the app's files.
- A free **Streamlit Community Cloud** account (share.streamlit.io). You sign in with your GitHub account.
- No command line and no programming: everything below happens in the web browser.

## B3. Put the files on GitHub (about 5 minutes)

1. Sign in at **github.com** → click **+** (top right) → **New repository**.
2. Name: e.g. `equity-valuation-framework`. Choose **Private** if only you should see the files.
   Do **not** tick "Add a README" (the project has one). Click **Create repository**.
3. On the new, empty repository page, click the link **"uploading an existing file"**.
4. Open the project folder in File Explorer and **drag these items** into the browser window:

   | Upload (required) | Upload (recommended) | Do NOT upload |
   |---|---|---|
   | `app.py` | `README.md` | `__pycache__` folders |
   | `requirements.txt` | `docs` folder | `.claude` folder |
   | `config` folder | `tests` folder | any saved `EVF_case_*.json` files |
   | `evf` folder | `tools` folder | downloaded reports or workbooks |
   | `.streamlit` folder | `.gitignore`, `requirements-dev.txt` | |

   Dragging a folder uploads everything inside it (this works in Chrome and Edge).
5. Wait until every file is listed, then click **Commit changes** at the bottom.
6. Check: the repository's front page should show `app.py`, `requirements.txt` and the folders `config`, `evf`
   and `.streamlit`.

## B4. Deploy on Streamlit Community Cloud (about 5 minutes)

1. Go to **share.streamlit.io** → **Continue with GitHub** → allow Streamlit to read your repositories
   (it asks once).
2. Click **Create app** → choose to deploy **from GitHub**.
3. Fill in:

   | Field | Value |
   |---|---|
   | Repository | `your-github-name/equity-valuation-framework` |
   | Branch | `main` |
   | Main file path | `app.py` |
   | App URL | optional: choose a short name |

4. Open **Advanced settings** → **Python version: 3.12** (the version the app was tested with). Leave
   *Secrets* empty: the app needs no keys or passwords. Save.
5. Click **Deploy**. The first start takes 2 to 5 minutes while the libraries in `requirements.txt` install. The app then
   opens on Module 1 with the "How this works" panel.

The Streamlit screens change from time to time, so labels may differ slightly from the ones above. The four values
in step 3 are what matter.

## B5. Check the online copy (2 minutes)

1. Sidebar → **Practice cases** → load *Practice 3: Diversified conglomerate*. Module 6 should show **Sum-of-the-parts**
   as **Primary** (C +3, D +2, P +1).
2. Click **9. Research report** → download the PDF. It should open and show a DRAFT banner (because of illustrative inputs).
3. Click **New analysis** → **Yes, erase**. The sidebar should say *new case*.
4. Open the app in a second browser tab. It should start empty, independent of the first tab.

## B6. Who can open it

- Your Streamlit workspace lets you set who may view the app: everyone with the link, or only people you invite by
  e-mail. Apps deployed from a **private** repository start as private. Look for **Share** or **Settings → Sharing**
  in the app's menu on share.streamlit.io.
- Free apps go to sleep after some days without visitors. The next visitor sees a "wake up" button, and the app
  restarts in about a minute. Nothing is lost, because nothing is stored.

## B7. Updating the online copy

Upload the changed files to the same GitHub repository (repository page → **Add file → Upload files**, using the same
folder structure) and click **Commit changes**. Streamlit notices the change and restarts the app within a minute or two.
Run `run_tests.bat` on your PC **before** uploading. A broken YAML file stops the online app from starting.

## B8. If the online app shows an error

| Message | Cause and fix |
|---|---|
| `ModuleNotFoundError` | `requirements.txt` is missing from the top level of the repository. Upload it next to `app.py`. |
| `FileNotFoundError ... config/reading17/...` | The `config` folder was not uploaded, or was uploaded inside another folder. It must sit next to `app.py`. |
| `yaml.scanner.ScannerError ... line N` | A YAML file was edited with broken indentation. Fix line N (compare with the line above), or upload the previous version. |
| App stuck on "installing" | Open **Manage app** (bottom right) → the log shows the step. Choose **Reboot app** from the menu. |

---

## Stage 7 checklist (what was delivered)

| Item | File | Tested |
|---|---|---|
| Exact library list (tested versions) | `requirements.txt`, `requirements-dev.txt` | Installed and all tests pass with these versions |
| One-time Windows setup, offers to install Python | `setup_windows.bat` | Run twice on this PC: with an existing environment and from scratch in an empty folder |
| Start the app | `run_app.bat` | Start-up command checked (see the Stage 7 report) |
| Run all tests | `run_tests.bat` | Yes |
| App settings (no usage statistics, simple toolbar) | `.streamlit/config.toml` | Yes (loaded by the app at start) |
| Keep private files out of GitHub | `.gitignore` | n/a |
| User guide | `README.md` | Read-through |
| Online deployment guide | this document | Steps written against the current Streamlit Community Cloud flow; **not executed** (needs your accounts) |
