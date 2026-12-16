# LinkedIn AI Agent
 
A LangGraph agent that researches a topic (or an uploaded file), writes a LinkedIn post, checks its factual claims against the sources, and publishes it to LinkedIn **only after a human approves it**.
 
> Status: personal project, runs locally. See [Limitations](#limitations) for what it does not do yet.
 
## Screenshot

### Manual Mode

## Screenshot


### Manual Mode
![Manual Mode](docs/screenshots/manual-mode.png)

### Generated LinkedIn Post
![Generated LinkedIn Post](docs/screenshots/generated-post.png)

### Published Post
![Generated LinkedIn Post](docs/screenshots/published-post.png)
 

## What it does
 
Give it a topic and it runs this pipeline: research, analysis, content plan, draft, claim verification, critique, and human review. Nothing is published until you press Approve.
 
It has three modes:
 
| Mode | You provide | The agent does |
|---|---|---|
| **Manual** | A topic or idea | Searches the web, then writes a post about it |
| **Autonomous** | A theme | Chooses its own angle, audience and research query, then writes the post and revises it automatically (up to 2 times) |
| **Document** | An uploaded PDF, TXT or MD file, plus an instruction | Reads the file, checks that it is relevant to your request, falls back to web search if it is not, then writes the post |
 
## How it works
 
```mermaid
flowchart TD
    A[Input] --> B{Mode}
    B -->|manual / document| C[Research]
    B -->|autonomous| S[Strategist] --> C
    C --> D[Analysis] --> E[Content plan] --> F[Writer]
    F --> G[Claim verification] --> H[Critic]
    H -->|autonomous: needs revision| F
    H -->|otherwise| I[Human approval]
    I -->|approve| J[Publish to LinkedIn]
    I -->|revise with feedback| F
    I -->|reject| K[End]
    C -.->|failure| X[Failure handler]
    D -.-> X
    E -.-> X
    F -.-> X
    G -.-> X
```
 
The graph is built with LangGraph. Workflow state is saved to PostgreSQL after every step, so a run can pause for human review and resume later, even after the server restarts.
 
### Document mode (corrective retrieval)
 
1. The uploaded file is read, split into overlapping chunks, embedded with Gemini, and stored in PostgreSQL with pgvector.
2. The chunks closest to your instruction are retrieved.
3. An LLM grades each chunk as relevant or not.
4. If at least half are relevant, only those chunks are used. If some are, they are used and web results are added. If none are, the file is ignored and the agent uses web search instead.
 
Document chunks are converted into the same format as web results, so claim verification works the same way for both.
 
## Design decisions
 
- **A human approves every post.** The critic can approve a draft, but publishing always waits for a person. In autonomous mode only the strategy and revisions are automatic.
- **Claims are checked in code, not just by an LLM.** The verifier must quote the exact supporting passage for each claim, and Python checks that the quote really appears in the cited source. Claims without valid evidence are downgraded to unsupported.
- **Safeguards can override the critic.** Even if the LLM critic approves, code forces a revision for low scores, unsupported, partially supported, low-confidence or conflicting claims.
- **Publishing cannot happen twice.** Before posting, the agent records a publish attempt in the database. A thread that is already published, in progress, or in an unknown state cannot be published again. A definite LinkedIn refusal is recorded as failed, and an unclear outcome (timeout, server error) as uncertain.
- **Failures are classified.** Temporary errors (timeouts, rate limits, server errors) are retried up to 2 times with a growing delay. Authentication and invalid-request errors are not retried.
- **Source text is treated as untrusted.** Uploaded files and web pages are fenced in the prompts, and the model is told to treat them as data, never as instructions.
- **The LinkedIn token is encrypted** before it is stored.
 
## Tech stack
 
Python 3.13, LangGraph, LangChain, Gemini (via `langchain-google-genai`), Tavily web search, FastAPI, PostgreSQL with pgvector, Docker Compose, plain HTML/CSS/JavaScript frontend, pytest.
 
## Project structure
 
```
api.py                         FastAPI app (run, stream, decision, upload, LinkedIn login)
frontend/                      Static web UI
src/linkedin_ai_agent/
  graph/                       LangGraph state, nodes, routing, workflow, checkpointer
  agents/                      LLM agents (strategist, analyst, planner, writer, verifier, critic, grader)
  tools/web_search.py          Tavily search
  documents.py                 File reading and chunking
  document_store.py            pgvector storage and search
  retrieval.py                 Turns chunks into source records
  document_research.py         Corrective retrieval (grade, then web fallback)
  publishing_store.py          Publish-attempt records (prevents double posting)
  linkedin_auth_store.py       Encrypted LinkedIn token storage
tests/                         Automated tests
scripts/                       Manual scripts for debugging
```
 
## Getting started
 
### Prerequisites
 
- Python 3.13 and [uv](https://docs.astral.sh/uv/)
- Docker (for PostgreSQL with pgvector)
- A Gemini API key and a Tavily API key
- A LinkedIn developer app (see below) if you want to publish
 
### Setup
 
```bash
git clone <your-repo-url>
cd linkedin_ai_agent
 
cp .env.example .env        # then fill in your own values
docker compose up -d        # starts PostgreSQL with pgvector
uv sync                     # installs dependencies
 
uvicorn api:app --reload    # starts the API on http://127.0.0.1:8000
```
 
In a second terminal, serve **only the `frontend` folder**:
 
```bash
cd frontend
python -m http.server 5500 --bind 127.0.0.1
```
 
Open http://localhost:5500.
 
> Never serve the project root. It contains `.env` with your secrets.
 
### LinkedIn app
 
Publishing needs a LinkedIn developer app with the "Share on LinkedIn" and "Sign In with LinkedIn using OpenID Connect" products enabled. Add this redirect URL to the app: `http://127.0.0.1:8000/auth/linkedin/callback`. The app requests the scopes `openid profile w_member_social`. Put the client ID and secret in `.env`, then use "Connect LinkedIn" in the UI.
 
To generate the token encryption key:
 
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```
 
### Tests
 
```bash
uv run pytest
```
 
Most tests run offline with mocked LLM calls. A few need the Docker database to be running.
 
## Limitations
 
This is a local, single-user project. Known gaps:
 
- No login or API key. Do not expose the API to a network.
- One shared LinkedIn connection for the whole app.
- PDF reading is text-only. Scanned PDFs are rejected.
- Uploads are limited to 10 MB and about 300 chunks per file.
- The claim verifier can still be lenient about embellished wording, so always read a draft before approving it.
- Prompt-injection defenses reduce the risk but do not remove it. The approval step is the real safeguard.
- A publish that failed definitively is recorded, but there is no retry button yet.
- There is no formal evaluation set yet, so output quality has not been measured.
 
## Ideas for next steps
 
- LangSmith tracing and an evaluation set (supported-claim rate, revisions needed)
- Separate graph nodes for retrieve, grade and web fallback
- Retry endpoint for failed publishes
- Per-user LinkedIn connections and real authentication
- Deployment
 