# CodeLens debug report

Date: 2026-11-12. Scope: the project as it exists now under `/home/suryansh/Projects/CodeLens` (Django API + indexing pipeline). There is no `frontend/` directory in this tree.

Checks that were actually run:

- `python manage.py check` — passed before and after the fixes.
- Imports: `chromadb`, `sentence_transformers`, `rest_framework`, `tree_sitter`, `numpy`, `requests` all import in `.venv`.
- `index_file` on a normal Python file and on a file with invalid UTF-8 bytes.
- Existing Chroma data at `data/chroma`: collection `codelens_chunks` has 65 vectors, dimension **384** (matches `BAAI/bge-small-en-v1.5`).
- URL reverse for `/` and `/api/repositories/1/search/`.

---

## 1. Opening `http://127.0.0.1:8001/` returned 404

**Issue.** `config/urls.py` only registered `admin/` and `api/repositories/`. Django is the API, not the website, so the empty path matched nothing. With `DEBUG = True` that shows the yellow “Page not found” page.

**Fix.** `GET /` now returns a small JSON index that lists the real endpoints (`backend/config/urls.py`). The UI is not served by this process.

**How to check.** Restart `runserver`, then open `http://127.0.0.1:8001/`. You should see JSON, not a 404.

---

## 2. Indexed code could not be searched

**Issue.** `POST /api/repositories/` clones, chunks, embeds, and writes Chroma, then deletes the checkout. There was no endpoint that called `ChromaVectorStore.search` or `embed_query`. After a successful index, the only thing a client got back was a summary. The vectors in `data/chroma` were stranded.

**Fix.** `POST /api/repositories/<id>/search/` with JSON `{"query": "...", "top_k": 5}`. It embeds the question with the BGE query prefix and filters Chroma with `repository_id` equal to that row’s id (stored as a string, which is what the pipeline already writes).

**How to check.**

```bash
curl -s -X POST http://127.0.0.1:8001/api/repositories/1/search/ \
  -H "Content-Type: application/json" \
  -d '{"query":"where is main defined?"}'
```

Use a real id from a repository you created through the API. Rows written earlier with `repository_id: "pipeline-test"` will not show up for a numeric Django id. That is expected.

---

## 3. A non-UTF-8 Python file aborted chunking

**Issue.** `chunker.node_to_chunk` and the module fallback in `indexer.py` called `.decode()` with the default strict UTF-8 decoder. Reproduced on a `.py` file containing byte `0xff`:

`UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff`

`pipeline.py` catches that and skips the **whole file**, so one bad byte dropped every function in that file.

**Fix.** Both decodes now use `errors="replace"`. The same bad file now yields a chunk instead of raising.

---

## 4. Every chunk was embedded one at a time, and the model was reloaded every request

**Issue.** `pipeline.py` called `embedding_provider.embed(document)` inside the batch loop. `get_embedding_provider()` constructed a new `SentenceTransformer("BAAI/bge-small-en-v1.5")` on every call. Indexing runs inside the HTTP request, so a medium repository could sit on `POST /api/repositories/` until the client gave up, then load the model again on the next try.

**Fix.**

- `LocalBGEProvider.embed_documents()` encodes a batch in one `model.encode` call.
- `pipeline.py` uses that method.
- `get_embedding_provider()` keeps one provider for the process.

The first request after a restart still pays the model load. Later requests reuse it.

---

## 5. Full `git clone` plus a short timeout

**Issue.** `clone_repository` cloned the full history with a 120 second timeout, then checked out the default-branch SHA. Large public repos fail that timeout and the API returns 500 with status `failed`.

**Fix.** Shallow `git clone --depth 1`, then `git fetch --depth 1 origin <sha>` and checkout, with a longer clone timeout (180s). The metadata step already records the default-branch tip, so the shallow fetch is the commit we just looked up.

---

## 6. Adding the same GitHub URL twice returned 500

**Issue.** `Repository.github_url` is unique. A second `POST` with the same URL raised `IntegrityError`, which the broad `except Exception` turned into HTTP 500 “Failed to save repository in database.”

**Fix.** `IntegrityError` is caught first and returned as **409** with `github_url: This repository has already been added.`

---

## 7. Chroma search assumed every result list was present

**Issue.** `ChromaVectorStore.search` indexed `results["documents"][0]` with no fallback. An empty or partial Chroma payload would raise `KeyError` / `TypeError` instead of returning no matches.

**Fix.** Missing lists are treated as empty. A query that matches nothing already returns `[[], [], [], []]` in the local Chroma install; the guard covers the other shape.

---

## 8. Django REST framework was not installed as an app

**Issue.** Views use DRF, but `INSTALLED_APPS` did not include `rest_framework`. `manage.py check` still passed. Some DRF features (exception handling, the browsable renderer) expect the app to be registered.

**Fix.** `"rest_framework"` was added to `INSTALLED_APPS` in `backend/config/settings.py`. `manage.py check` still passes.

---

## Still true after these fixes (not changed)

These are limits of the current code, not crashes that were reproduced and patched.

| Limit | Why it is still there |
| --- | --- |
| Indexing is synchronous | `POST /api/repositories/` waits for clone + embed so it can return `indexing_summary`. A huge repo can still exceed a browser timeout. A background job would change that response. |
| Only Python is embedded | `pipeline.py` keeps files whose suffix is `.py`. The scanner lists JS, TS, Go, and others, then the pipeline drops them. `parser.py` only has the Python grammar. |
| Checkout is deleted | `views.py` `finally` removes the temp clone after indexing. File contents that were embedded remain inside Chroma documents. There is no “open this file” API. |
| Embedding model is BGE-small English | `BAAI/bge-small-en-v1.5`, 384 dimensions, about 512 input tokens. Long functions are truncated by the model. Existing `codelens_chunks` vectors are already 384-d, so they match this model. Do not point this collection at a different dimension without a new collection. |
| No frontend in the repo | `frontend/` is not present. `http://127.0.0.1:8001/` is the API. A Next.js UI would be a separate process. |
| `neuron_explorer.py` | Unrelated console neuron demo at the repo root. It is not imported by Django. |

---

## How to run after the fixes

```bash
cd /home/suryansh/Projects/CodeLens
docker compose up -d
source .venv/bin/activate
cd backend
python manage.py check
python manage.py runserver 8001
```

Create (this call blocks until indexing finishes):

```bash
curl -s -X POST http://127.0.0.1:8001/api/repositories/ \
  -H "Content-Type: application/json" \
  -d '{"github_url":"https://github.com/pallets/flask"}'
```

Search with the `id` from that JSON:

```bash
curl -s -X POST http://127.0.0.1:8001/api/repositories/ID/search/ \
  -H "Content-Type: application/json" \
  -d '{"query":"where is the Flask application class defined?"}'
```

Restart the server after pulling these changes so it loads the new URLs and the shared embedding provider.
