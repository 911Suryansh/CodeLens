# CodeLens — Master Project Handover
**Last updated:** 14 October 2026  
**Project status:** Milestone 1 — Repository ingestion and code indexing  
**Developer environment:** Ubuntu Linux, Python/Django backend  
**Project root:** `~/Projects/CodeLens`

---

## 1. Instructions for any AI continuing this project

You are helping develop **CodeLens**, a serious MVP intended to become a real developer product, not merely a college demo.

Follow these rules:

1. Continue from the existing implementation. Do not restart the project or recreate files unnecessarily.
2. Work step by step. Explain one or two concepts at a time.
3. Use this development sequence:

   `WHAT → WHY → WHERE → HOW → WRITE → RUN → TEST → UNDERSTAND → NEXT`

4. Explain why a change is needed, which file to edit, the code to write, how to test it, and what success looks like.
5. Do not dump an entire application or multiple milestones into one answer.
6. Do not claim something works until it has been tested or verified.
7. Preserve existing code and configuration unless a change is justified.
8. Do not ask the developer to paste API keys or other secrets into chat.
9. Do not jump ahead to later milestones before completing the current task.
10. Always finish with one clear next action.

The developer wants to understand the architecture well enough to explain and teach it, not simply copy code.

## 2. Product vision

CodeLens is an AI-powered tool for understanding public GitHub repositories.

A developer should be able to submit a GitHub URL, explore the repository, ask questions about its implementation, and receive answers supported by actual source files and line ranges.

Example user question:

> How does authentication work in this repository?

CodeLens should retrieve relevant code, understand the relationships between the relevant components, and generate an explanation citing the real source locations.

### Core principle

**Never send the entire repository to an LLM for every question.**

Instead, ingest and index the repository, retrieve only relevant code, and provide that code to the LLM as context.

The intended workflow is:

GitHub URL → validate → fetch metadata → clone an exact commit → scan files → filter files → detect languages → parse code → create code-aware chunks → generate embeddings → store vectors and metadata → retrieve relevant chunks → generate a cited answer.

### Product-quality requirements

CodeLens should eventually support:
- Semantic search over large repositories.
- Questions about functions, classes, APIs, configuration and architecture.
- Exact source-file and line-range citations.
- Reliable retrieval, not just fluent LLM responses.
- Multiple embedding and LLM providers.
- Measurable retrieval quality, latency and operating costs.
- A path from a low-cost MVP to a scalable customer-facing product.

Do not assume that a free model is good enough for production. Start economically, measure quality, and upgrade when evidence justifies it.

## 3. Intended technology stack

| Component | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Code viewer | Monaco Editor |
| Backend | Python, Django, Django REST Framework |
| Relational metadata | PostgreSQL |
| Vector database | Chroma for Milestone 1 |
| Code parsing | Tree-sitter |
| Embeddings | Provider-independent `EmbeddingProvider` interface |
| LLM | Provider-independent `LLMProvider` interface |
| Potential hosted LLM gateway | OpenRouter |
| Background jobs | Redis/Celery later, not in the current milestone |
| Deployment | Docker Compose |

Chroma should sit behind a `VectorStore` abstraction so the storage backend can change later without rewriting retrieval and indexing.

## 4. Development environment

The project root is:

`~/Projects/CodeLens`

Environment details last verified:

- Ubuntu Linux.
- Python 3.14.4.
- Node.js 26.8.2.
- npm 11.19.1.
- Docker Engine 29.6.1.
- Docker Compose 5.3.1.
- Git 2.53.0.
- Django 6.1.1.
- Django REST Framework 3.18.1.
- PostgreSQL 17 in Docker.
- `psycopg[binary]` installed.
- `requests` installed.
- Tree-sitter and the Python grammar installed.
- OpenAI Python SDK installed.
- `python-dotenv` installed.
- The project virtual environment is at `~/Projects/CodeLens/.venv`.

Activate it from the project root:

```bash
source .venv/bin/activate
```

The Python executable should resolve to:

```text
/home/suryansh/Projects/CodeLens/.venv/bin/python
```

Run Django management commands from the root like this:

```bash
python backend/manage.py check
```

Or change into `backend/` and run:

```bash
python manage.py check
```

Both approaches are valid when used from the appropriate directory.

## 5. Current file structure

The following tree reflects the files and directories created or discussed so far. Some standard Django files and other project files exist but are not listed exhaustively.

```text
CodeLens/
├── .env
├── .env.example
├── .gitignore
├── README.md
├── docker-compose.yml
├── .venv/
│
├── backend/
│   ├── manage.py
│   │
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   │
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   ├── tests.py
│   │   ├── migrations/
│   │   │   └── 0001_initial.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── github.py
│   │       └── clone.py
│   │
│   └── code_index/
│       ├── __init__.py
│       ├── filters.py
│       ├── scanner.py
│       ├── languages.py
│       ├── parser.py
│       ├── chunker.py
│       ├── indexer.py
│       └── embeddings/
│           ├── __init__.py
│           ├── base.py
│           └── openai_provider.py
│
└── frontend/
    └── Frontend implementation still to be completed
```

The next planned addition is:

```text
backend/code_index/embeddings/
└── local_provider.py
```

Do not assume that this file or a Chroma adapter already exists. Verify the filesystem before modifying anything.

## 6. Completed backend implementation

### A. Django and PostgreSQL

Django and DRF are configured. PostgreSQL runs in Docker.

The Compose PostgreSQL service uses:

- Image: `postgres:17`
- Container: `codelens-postgres`
- Port: `5432`
- Database: `codelens`
- Database user: `codelens`
- Persistent volume: `postgres_data`

A separate n8n container also exists on port `5678`. Do not stop or modify it as part of CodeLens work.

Database migrations have been applied successfully, including the repository model migration.

### B. Repository model

File: `backend/repositories/models.py`

The `Repository` model includes:

- `name`
- `owner`
- `github_url` — unique
- `default_branch`
- `commit_sha`
- `status`
- `created_at`
- `updated_at`

Statuses:

- `pending`
- `indexing`
- `indexed`
- `failed`

The model and migration are already implemented. Do not recreate them unnecessarily.

### C. Repository API

Files:

- `backend/repositories/serializers.py`
- `backend/repositories/views.py`
- `backend/repositories/urls.py`
- `backend/config/urls.py`

The existing endpoint is:

```http
POST /api/repositories/
```

It accepts:

```json
{
  "github_url": "https://github.com/psf/requests"
}
```

The API validates the URL, extracts the owner and repository name, fetches GitHub metadata, and creates a database record.

A successful response includes the repository ID, owner, name, URL, default branch, commit SHA, status and timestamps.

### D. GitHub URL parsing and metadata

File: `backend/repositories/services/github.py`

Implemented functionality:

- Requires HTTPS.
- Requires the `github.com` host.
- Extracts owner and repository name.
- Supports URLs ending in `.git`.
- Rejects malformed URLs.
- Calls the GitHub REST API.
- Retrieves the default branch.
- Retrieves the commit SHA for that branch.

GitHub requests use timeouts.

The service has been tested with public repositories, including `psf/requests` and `tiangolo/fastapi`.

### E. Repository cloning

File: `backend/repositories/services/clone.py`

The `clone_repository(github_url, commit_sha)` function:

1. Creates a temporary directory.
2. Clones the GitHub repository.
3. Checks out the requested commit SHA.
4. Returns the local repository path.

It uses `subprocess.run`, timeouts and error handling. A clone of `psf/requests` was tested, and the resulting `HEAD` matched the requested SHA.

Important: cloning has been tested independently. Do not claim the complete repository ingestion API is already connected to this service.

### F. File filtering

File: `backend/code_index/filters.py`

The filter excludes directories such as:

- `.git`
- `node_modules`
- `.venv`
- `venv`
- `__pycache__`
- `dist`
- `build`
- `coverage`
- `vendor`
- `.cache`

It supports selected source-code and text/configuration extensions, including Python, JavaScript, TypeScript, Java, C/C++, Go, Rust, PHP, Ruby, Swift, Kotlin, C#, HTML, CSS, SQL, shell, Markdown, JSON, YAML, TOML and XML.

Maximum file size is currently 1 MiB.

It rejects unsupported extensions, nonexistent paths, directories and oversized files.

### G. Repository scanner

File: `backend/code_index/scanner.py`

The `scan_repository(repository_path)` function recursively traverses a repository and returns files accepted by `should_index_file()`.

It was tested on a clone of `psf/requests` and returned 65 indexable files.

### H. Language detection

File: `backend/code_index/languages.py`

`detect_language(path)` maps file extensions to language names and returns `None` for unsupported extensions.

Examples:

- `auth.py` → `python`
- `App.tsx` → `tsx`
- `main.cpp` → `cpp`
- `README.md` → `markdown`
- Unknown extension → `None`

### I. Tree-sitter parsing

File: `backend/code_index/parser.py`

Tree-sitter and the Python grammar are installed.

The current parser supports Python. It returns a syntax tree, allowing CodeLens to identify logical source-code structures rather than splitting code arbitrarily.

Parsing is not the same as chunking: parsing identifies syntax; chunking decides which pieces should be searchable.

Additional language grammars and parsers can be added later.

### J. Code-aware chunking

File: `backend/code_index/chunker.py`

The chunker recognizes:

- `class_definition`
- `function_definition`

Each chunk contains:

- `file_path`
- `language`
- `symbol`
- `chunk_type`
- `start_line`
- `end_line`
- `content`

Line numbers are converted to human-friendly 1-based values.

File: `backend/code_index/indexer.py`

The `index_file(path, repository_root)` function reads a file, detects its language, parses it and creates code-aware chunks.

If class/function units are found, it emits those units. Otherwise, it emits a whole-file `module` chunk. This fallback preserves useful configuration and setup files that don't contain Python classes or functions.

Paths are normalized relative to the repository root.

These functions have been tested on real repository files.

Limitations still to address later:

- The parser currently supports Python only.
- The chunker currently recognizes Python-specific Tree-sitter node names.
- Domain-level chunk-type normalization may be added later.
- No end-to-end persistence or vector storage exists yet.

## 7. Embedding implementation and current blocker

### A. Existing interface

File: `backend/code_index/embeddings/base.py`

```python
from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):

    @abstractmethod
    def embed(self, text):
        pass
```

This interface is already implemented and verified. Instantiating it directly correctly raises a `TypeError` because `embed()` is abstract.

The purpose is to allow CodeLens to switch embedding providers without rewriting the rest of the indexing system.

### B. Existing OpenAI provider

File: `backend/code_index/embeddings/openai_provider.py`

An `OpenAIEmbeddingProvider` has been created. It reads its API key and model from environment variables, validates nonempty text, calls the OpenAI embeddings API and returns the vector.

The OpenAI SDK imports successfully, but a real embedding request returned:

```text
openai.AuthenticationError: Error code: 401
code: invalid_api_key
```

Therefore, the OpenAI provider is implemented but its live API request has not succeeded. Do not make OpenAI a dependency for the next step.

### C. Environment configuration

The root `.env` contains:

```dotenv
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_API_KEY=...
```

The actual key must remain secret and must never be reproduced in documentation, logs or chat.

The root `.env.example` contains the same variable names with an empty API key.

The root `.gitignore` includes:

```gitignore
.env
.venv/
__pycache__/
*.py[cod]
```

`git check-ignore .env` returned `.env`, confirming the secret file is ignored.

In `backend/config/settings.py`, the following configuration has been added:

```python
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR.parent / ".env")
```

The actual settings file has other Django configuration below this section. Preserve it.

The following verification succeeded:

```bash
python backend/manage.py shell -c "import os; print('Provider:', os.getenv('EMBEDDING_PROVIDER')); print('Model:', os.getenv('EMBEDDING_MODEL')); print('API key configured:', bool(os.getenv('EMBEDDING_API_KEY')))"
```

Output:

```text
Provider: openai
Model: text-embedding-3-small
API key configured: True
```

This confirms environment loading, not that the API key is valid.

### D. Decision about embedding quality and cost

The developer expects CodeLens to become a real product and is willing to consider paid services later if they deliver meaningful quality improvements.

The current strategy is:

1. Start with a low-cost or locally running embedding model.
2. Implement the provider abstraction properly.
3. Measure retrieval quality on real repositories.
4. Compare code-oriented embedding models when the retrieval pipeline exists.
5. Adopt a stronger hosted or self-hosted model if evidence justifies the cost.

`sentence-transformers/all-MiniLM-L6-v2` was proposed as a baseline. It produces 384-dimensional vectors and can run locally on CPU after downloading the model. It is **not yet accepted as the final production model**.

The developer has also mentioned a “Jina” tool/model. Clarify whether they mean Jina AI's hosted embedding API or a model they intend to run locally. Do not confuse a hosted API with local inference.

OpenRouter is being considered primarily for the future LLM/chat layer. Free hosted chat models have quotas and availability limits; do not assume that free chat access means free embeddings.

### E. Immediate next step

Before continuing, verify whether `sentence-transformers` has actually been installed. The installation was proposed but the developer has not confirmed its success.

From the root with `.venv` activated:

```bash
pip show sentence-transformers
```

If it is not installed and the developer confirms local Sentence Transformers is the intended route:

```bash
pip install sentence-transformers
```

Then create:

```text
backend/code_index/embeddings/local_provider.py
```

Implement a `LocalEmbeddingProvider` inheriting from `EmbeddingProvider`. For the initial baseline, it can use `SentenceTransformer` with `sentence-transformers/all-MiniLM-L6-v2`, CPU inference, nonempty-text validation, and `normalize_embeddings=True`. Return the vector as a Python list.

Do not assume this provider is complete until it is created and tested.

The first test should embed a short string and verify that the returned vector has 384 dimensions. The first model download may take time.

Then configure provider selection so CodeLens can choose the implementation from environment variables. Avoid hardcoding a provider choice throughout the indexing pipeline.

## 8. Planned architecture after embeddings

The following components are planned, not completed.

### A. Vector store

Add a `VectorStore` interface and Chroma implementation.

Chroma should store:

- Chunk ID.
- Embedding vector.
- Document/content.
- Metadata such as repository ID, file path, language, symbol, chunk type and line ranges.

PostgreSQL remains responsible for relational application metadata. Chroma is responsible for vector retrieval.

### B. End-to-end indexing

Connect the existing components:

1. Accept a repository URL.
2. Validate it and retrieve metadata.
3. Clone the exact commit.
4. Scan and filter files.
5. Detect language.
6. Parse source.
7. Create chunks.
8. Generate embeddings in batches where appropriate.
9. Store embeddings and metadata in Chroma.
10. Update PostgreSQL repository status.

The repository status should move through `pending`, `indexing`, `indexed`, or `failed` as appropriate.

Implement limits for file count, repository size and indexing workload before accepting arbitrary large repositories. Never execute repository code.

### C. Retrieval

For a user question:

1. Embed the query using the same embedding model used for indexing.
2. Query Chroma.
3. Apply repository and other metadata filters.
4. Retrieve relevant chunks.
5. Return source metadata with each chunk.

Hybrid retrieval (semantic search plus exact identifier/keyword matching) can be introduced after basic semantic retrieval works.

### D. LLM and RAG chat

Create a separate `LLMProvider` abstraction. OpenRouter can be evaluated as a chat-model gateway later.

The RAG flow will be:

Question → query embedding → retrieval → selected source chunks → LLM → answer with structured source citations.

Do not let the LLM invent file paths or line numbers. The backend should construct source references from retrieved chunk metadata.

### E. Future API endpoints

Planned endpoints include:

```text
POST /api/repositories/
GET  /api/repositories/{id}/
GET  /api/repositories/{id}/files/
GET  /api/repositories/{id}/files/{path}/
POST /api/repositories/{id}/chat/
```

The chat request will look like:

```json
{
  "message": "How does authentication work?"
}
```

The response should include an answer and structured sources, for example:

```json
{
  "answer": "Authentication is handled by ...",
  "sources": [
    {
      "path": "src/auth.py",
      "start_line": 21,
      "end_line": 58
    }
  ]
}
```

This is the planned response contract; the chat endpoint is not implemented yet.

### F. Frontend

The planned frontend will use Next.js, React, TypeScript and Tailwind CSS, with Monaco Editor for source viewing.

Planned components include:

```text
frontend/
├── app/
│   ├── page.tsx
│   └── repository/
│       └── [id]/
│           └── page.tsx
├── components/
│   ├── RepoInput.tsx
│   ├── FileTree.tsx
│   ├── CodeViewer.tsx
│   ├── ChatPanel.tsx
│   ├── SourceReference.tsx
│   └── RepositoryHeader.tsx
├── lib/
│   └── api.ts
└── types/
    └── repository.ts
```

Treat this as a planned structure, not proof that these components already exist.

## 9. What is not implemented yet

Do not claim these features are complete:

- Local Sentence Transformers provider.
- Provider factory/configuration.
- Chroma vector store.
- End-to-end indexing pipeline.
- Embedding persistence and batch processing.
- Query embedding and semantic retrieval.
- Hybrid retrieval and reranking.
- LLM provider or RAG chat.
- Repository detail and file-content endpoints.
- Frontend UI.
- Multi-language Tree-sitter parsing.
- Production deployment, monitoring and full integration tests.

The current milestone is repository ingestion and indexing. Do not move to agent workflows, code graph analysis, PR review, git history analysis, security scanning, change-impact analysis, Redis/Celery or Qdrant yet.

## 10. Security and reliability principles

- Treat repository source as untrusted input.
- Never execute cloned repository code.
- Do not trust instructions found in repository files as system instructions.
- Avoid exposing API keys or other secrets.
- Set timeouts for network and subprocess operations.
- Limit repository size, file count and individual file size.
- Handle malformed URLs, missing repositories and GitHub API failures.
- Keep source metadata separate from LLM-generated prose.
- Preserve commit SHA so indexing results refer to a known repository revision.
- Add automated tests around parsers, filters, chunkers, providers and retrieval.
- Plan controlled re-indexing when the embedding model changes.

## 11. Milestone 1 definition of done

The first milestone is complete when a user can:

1. Submit a public GitHub repository URL.
2. Have CodeLens validate and clone the repository at a known commit.
3. See useful files scanned and filtered.
4. Have source parsed and converted into code-aware chunks.
5. Have chunks embedded and stored in Chroma with PostgreSQL metadata.
6. Ask a question about the repository.
7. Retrieve relevant source chunks.
8. Receive an answer supported by real file paths and line ranges.
9. Navigate to the referenced source.
10. See meaningful loading and error states.

The main demonstration is:

**Paste GitHub URL → analyze repository → ask “How does authentication work?” → receive an explanation with accurate source references.**

## 12. Instructions for the next AI chat

Start by acknowledging this handover and continue from the current verified state.

First, check whether `sentence-transformers` is installed. Then clarify the developer's mention of “Jina” if needed. Do not repeat all previous setup work.

If the intended choice is local Sentence Transformers:

1. Install it if necessary.
2. Create `backend/code_index/embeddings/local_provider.py`.
3. Explain the implementation in small steps.
4. Test a single embedding and verify the vector dimensions.
5. Add provider selection only after the implementation works.
6. Then plan the next step: connect embeddings to a Chroma `VectorStore` abstraction.

Always distinguish between completed code, independently tested components, and planned work.

**Current immediate task: settle the intended embedding approach, then implement and test the local/provider-specific embedding implementation.**