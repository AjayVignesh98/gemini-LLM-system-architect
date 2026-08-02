# System Design Architect Agent

A full-stack web application that uses Google Gemini (via LangGraph) to design system architectures. You describe a system in plain English, and two AI agents — an **Architect** and a **Reviewer** — collaborate to produce an architecture plan and a visual architecture diagram.

The frontend is built with **React + TypeScript + Vite**, and the backend is built with **FastAPI (Python) + LangGraph**. The whole flow streams live updates to the screen as the agents work.

---

## Table of Contents

1. [About the Project](#1-about-the-project)
2. [Tech Stack](#2-tech-stack)
3. [How the App Works (Overview)](#3-how-the-app-works-overview)
4. [Project Structure](#4-project-structure)
5. [Frontend (React + TypeScript)](#5-frontend-react--typescript)
6. [Backend (FastAPI + LangGraph)](#6-backend-fastapi--langgraph)
7. [End-to-End Flow (Step by Step)](#7-end-to-end-flow-step-by-step)
8. [Configuration (Environment Variables)](#8-configuration-environment-variables)
9. [Running Tests](#9-running-tests)
10. [Troubleshooting & FAQ](#10-troubleshooting--faq)
11. [Notes & Roadmap](#11-notes--roadmap)
12. [License](#12-license)

---

## 1. About the Project

System design interviews and platform planning are hard because they require thinking about many things at once: services, data flow, databases, queues, caches, security, and costs. This project automates the first pass at that thinking.

Here is what the application does:

- **Takes a prompt** from the user, for example: _"Design a secure multi-tenant SaaS platform for analytics."_
- **Runs two AI agents** in sequence:
  1. **Architect agent** — drafts an architecture plan with services, data flow, and key concerns.
  2. **Reviewer agent** — reviews the plan for security, resilience, scalability, and cost tradeoffs.
- **Streams updates live** to the browser so you can watch each agent work in real time.
- **Generates an architecture diagram** (SVG image) based on the kind of system you described (SaaS, IoT, streaming media, or generic distributed platform).
- **Works even without an API key** — if Gemini is not available, the backend gracefully falls back to deterministic mock responses so you can still explore the UI and code.

### Who is this for?

- Developers learning how to build a **multi-agent LLM system** with LangGraph.
- Engineers practicing **system design**.
- Anyone who wants a reusable starting point for a **React + FastAPI + Gemini** full-stack app.

---

## 2. Tech Stack

| Layer     | Technology                          | Why it is used                                              |
| --------- | ----------------------------------- | ----------------------------------------------------------- |
| Frontend  | React 19 + TypeScript               | Fast, type-safe UI development                              |
| Frontend  | Vite 8                              | Instant dev server and fast production builds               |
| Frontend  | pnpm                                | Fast and disk-efficient package manager                     |
| Backend   | Python 3.12                         | Modern, clean language for AI workflows                     |
| Backend   | FastAPI                             | Async web framework with automatic OpenAPI docs             |
| Backend   | Uvicorn                             | High-performance ASGI server                                |
| Backend   | LangGraph                           | Builds the multi-agent state graph (Architect → Reviewer)   |
| Backend   | LangChain Google GenAI              | Connects to Google Gemini models                            |
| Backend   | Google Gemini (gemini-2.0-flash)    | The LLM powering the Architect and Reviewer agents          |
| Backend   | pydantic                            | Request validation and typed data models                    |
| Testing   | pytest + FastAPI TestClient         | Automated tests for the backend                             |
| DevOps    | Docker & Docker Compose             | Containerized backend, one-command startup                  |
| API       | Server-Sent Events (SSE)            | Streams agent progress from backend to frontend             |

---

## 3. How the App Works (Overview)

```
 User types a system description
            │
            ▼
   ┌─────────────────────┐
   │  React Frontend      │  captures the prompt
   └─────────┬───────────┘
             │  POST /design/stream  (JSON)
             ▼
   ┌─────────────────────┐
   │  FastAPI Backend     │  starts a LangGraph workflow
   └─────────┬───────────┘
             │
        ┌────▼────┐
        │Architect│  drafts the architecture plan
        └────┬────┘
             ▼
        ┌────▼────┐
        │Reviewer │  validates the plan (security, resilience, cost)
        └────┬────┘
             ▼
        ┌──────────┐
        │ Finalize │  merges outputs + generates SVG diagram
        └────┬─────┘
             │  streams events (SSE) back to the browser
             ▼
   ┌─────────────────────┐
   │  React Frontend      │  renders timeline + architecture diagram
   └─────────────────────┘
```

**Key idea:** the backend streams small "status update" events to the frontend as each agent runs. The frontend listens to that stream (Server-Sent Events) and updates the UI live — no page refresh needed.

---

## 4. Project Structure

```
gemini-LLM-system-architect/
│
├── backend/                       # Python FastAPI service
│   ├── app.py                     # Main application: API, agents, workflow, SVG diagram
│   ├── Dockerfile                 # Builds the backend container image
│   ├── docker-compose.yml         # One-command Docker startup for the backend
│   ├── requirements.txt           # Python dependencies
│   ├── pyproject.toml             # Project metadata (name, version, deps)
│   ├── .env.example               # Template for environment variables
│   └── tests/
│       └── test_app.py            # pytest tests for the backend
│
├── frontend/                      # React + TypeScript + Vite app
│   ├── index.html                 # HTML entry point
│   ├── package.json               # Frontend dependencies and scripts
│   ├── vite.config.ts             # Vite configuration
│   ├── tsconfig*.json             # TypeScript configuration
│   ├── eslint.config.js           # ESLint rules
│   ├── pnpm-lock.yaml             # Lockfile (exact versions)
│   ├── public/                    # Static assets (favicon, icons)
│   └── src/
│       ├── main.tsx               # React bootstrap (entry point)
│       ├── App.tsx                # Main component: prompt form, stream, diagram
│       ├── App.css                # Component styles
│       └── index.css              # Global styles
│
├── docs/
│   └── screenshots/               # UI screenshots used in this document
│
├── .gitignore                     # Files/folders ignored by git
└── README.md                      # This document
```

---

## 5. Frontend (React + TypeScript)

The frontend is a single-page app. It shows a hero section with a text area where you describe your system, a **Generate architecture** button, an **Agent stream** panel that lists live status updates, and an **Architecture diagram** panel that shows the final SVG image.

### 5.1 Prerequisites

To work on or run the frontend, you need:

- **Node.js** (v18 or newer) — the runtime for JavaScript/TypeScript tooling.
- **pnpm** — the package manager used by this project.
  - Install it once with: `npm install -g pnpm` (or use Corepack: `corepack enable`).
- **Basic familiarity with:**
  - React (components, hooks like `useState`).
  - TypeScript (types, interfaces).
  - Fetch API and reading a streaming HTTP response.

### 5.2 Installation

```bash
# 1. Go into the frontend folder
cd frontend

# 2. Install all dependencies (uses the pnpm-lock.yaml for exact versions)
pnpm install
```

### 5.3 Running the Frontend

```bash
pnpm dev
```

Then open `http://localhost:5173` in your browser.

Other useful scripts (defined in `frontend/package.json`):

```bash
pnpm build      # Type-check + create a production build in /dist
pnpm lint       # Run ESLint over the source
pnpm preview    # Preview the production build locally
```

### 5.4 How the Frontend Works (Step by Step)

The main logic lives in `frontend/src/App.tsx`. Here is what happens when you use it:

1. **User types a prompt** into the `<textarea>` (there is a default example pre-filled so you can try it instantly).
2. **Clicking "Generate architecture"** calls `submitPrompt()`, which:
   - Clears any previous steps, diagram, and error.
   - Sets `loading = true` so the button shows "Generating…".
   - Sends a `POST` request to `http://localhost:8000/design/stream` with the prompt and some default context.
3. **Reading the stream:** the response is a Server-Sent Events (SSE) stream. The code uses `fetch` + `reader.read()` to read the body chunk by chunk:
   - Chunks are decoded and split on blank lines (`\n\n`).
   - Each event line that starts with `data:` is parsed as JSON.
4. **Handling events:**
   - If the JSON has `type: "architecture-diagram"`, it contains a base64-encoded SVG image. This is stored in the `diagram` state and rendered as an `<img>`.
   - Otherwise, the JSON is a step object (`{ agent, message, status }`) and is appended to the `steps` state, which renders as a timeline item with a green dot.
5. **Rendering:** the screen is a two-column grid:
   - Left panel — **Agent stream** timeline.
   - Right panel — **Architecture diagram**.
   - On small screens (under 900px) the columns stack vertically.
6. **Errors:** if the request fails, an error card is shown instead of the panels.

### 5.5 Frontend Screenshots

**Home / landing screen** (prompt input + Generate button):

![Home screen](docs/screenshots/ui-home.jpeg)

**Agent stream timeline** while the workflow runs:

![Agent stream](docs/screenshots/ui-agent-stream.jpeg)

**Generated architecture diagram:**

![Architecture diagram](docs/screenshots/ui-architecture-diagram.jpeg)

---

## 6. Backend (FastAPI + LangGraph)

The backend is a Python web service that exposes two main endpoints and runs a LangGraph state machine. It also generates the architecture diagram as an SVG image when the workflow finishes.

### 6.1 Prerequisites

To work on or run the backend, you need:

- **Python 3.12 or newer** — the language runtime.
- **pip** — Python's package installer (comes with Python).
- **(Optional) A Google Gemini API key** — required for real AI responses.
  - Get one at [Google AI Studio](https://aistudio.google.com/). It's free to start.
- **(Optional) Docker** — if you prefer running the backend in a container.
- **Basic familiarity with:**
  - Python (functions, type hints, async/await).
  - FastAPI (routes, Pydantic models).
  - The concept of a state machine / workflow graph.

### 6.2 Installation

```bash
# 1. Go into the backend folder
cd backend

# 2. (Recommended) Create a virtual environment to keep dependencies isolated
python -m venv .venv

# 3. Activate it
#    On Windows (PowerShell):
.venv\Scripts\Activate.ps1
#    On macOS / Linux:
source .venv/bin/activate

# 4. Install dependencies
python -m pip install -r requirements.txt
```

### 6.3 Running the Backend (locally)

```bash
cd backend
uvicorn app:app --reload --port 8000
```

- The API will be available at `http://localhost:8000`.
- Interactive API docs (Swagger UI): `http://localhost:8000/docs`.
- Health check: `http://localhost:8000/health` — returns `{"status": "ok"}`.

### 6.4 Running the Backend (Docker)

Build and run a single container:

```bash
cd backend
docker build -t system-design-agent .
docker run -p 8000:8000 system-design-agent
```

### 6.5 Running the Backend (Docker Compose)

A ready-made `docker-compose.yml` lives in the `backend/` folder. It builds the image, maps port 8000, loads your environment variables, and mounts your source code so changes are picked up automatically.

```bash
cd backend

# 1. Create your environment file from the template (do this once)
cp .env.example .env
#    On Windows PowerShell:
#    Copy-Item .env.example .env

# 2. Start the service (first run builds the image)
docker compose up -d

# 3. Check logs
docker compose logs -f

# 4. Stop the service
docker compose down
```

What the compose file does (`backend/docker-compose.yml`):

| Setting            | Value                                        | Purpose                                              |
| ------------------ | -------------------------------------------- | ---------------------------------------------------- |
| `build.context`    | `.` (the backend folder)                     | Tells Docker where the code and Dockerfile live      |
| `container_name`   | `system-design-agent-backend`                | Fixed, recognizable container name                   |
| `ports`            | `8000:8000`                                  | Exposes the API on your host at port 8000            |
| `env_file`         | `.env`                                       | Injects `GEMINI_API_KEY` and any other secrets       |
| `volumes`          | `./:/app`                                    | Live-mounts source code for development (hot reload) |
| `command`          | `uvicorn ... --reload`                       | Runs the dev server with auto-restart on file change |
| `restart`          | `unless-stopped`                             | Restarts the container if it crashes or Docker boots |

### 6.6 API Endpoints

| Method | Endpoint          | Description                                                                      |
| ------ | ----------------- | -------------------------------------------------------------------------------- |
| GET    | `/health`         | Liveness check. Returns `{"status": "ok"}`.                                       |
| POST   | `/design`         | Accepts a prompt and starts a workflow (simple acknowledgement).                  |
| POST   | `/design/stream`  | Accepts a prompt and streams agent updates as Server-Sent Events (SSE).           |

Example request to `/design/stream`:

```json
{
  "prompt": "Design a secure multi-tenant SaaS platform for analytics",
  "context": "Produce a practical architecture with resilience."
}
```

The response is a text/event-stream where each event is a `data:` line containing JSON, for example:

```
data: {"agent":"Architect","message":"Drafting services, data flows, and boundaries","status":"in_progress"}

data: {"type":"architecture-diagram","image":"data:image/svg+xml;base64,..."}
```

### 6.7 How the Backend Works (Step by Step)

All of the logic is in `backend/app.py`. Here is the journey of a request:

1. **Request validation** — FastAPI receives the JSON body and validates it against the Pydantic model `DesignRequest` (`prompt` is required, `context` is optional).
2. **Build the LLM** (`_build_llm()`):
   - Reads `GEMINI_API_KEY` from the environment.
   - If there is no key, returns `None` → the app later falls back to mock responses.
   - Otherwise tries to connect to Gemini models in order (`gemini-2.0-flash`, then `gemini-1.5-flash`, then `gemini-1.5-pro`) and returns the first one that works.
3. **Build the workflow** (`_build_workflow()`) — this is a LangGraph state machine with four nodes:
   - `START` → `architect` → `reviewer` → `finalize` → `END`
   - `architect` calls the LLM with a system prompt ("You are an expert principal software architect…") and builds the plan.
   - `reviewer` calls the LLM with the architect's output and reviews it for security, resilience, scalability, and cost.
   - `finalize` merges both outputs into one `final_design` string.
4. **Stream execution** (`run_agent_workflow()`):
   - Yields an initial event ("Preparing Gemini architect agent").
   - Iterates the workflow with `stream_mode="updates"`, yielding a status event whenever the architect, reviewer, or finalize node produces output.
   - When `finalize` completes, it generates the diagram and yields one final event with the SVG.
5. **Diagram generation** (`_build_diagram_svg()`):
   - Detects the system type from keywords in the prompt (e.g. "saas", "iot", "video") and picks a title + color theme.
   - Picks a component list via `_infer_components()` (e.g. Client, API Gateway, Database, Cache, Queue…).
   - Lays the components out in a grid and draws them as styled `<rect>` nodes with connecting `<line>` edges inside an SVG.
   - The SVG is base64-encoded and sent to the frontend as a data URL.
6. **SSE streaming** (`/design/stream`): wraps the generator in a `StreamingResponse` with `media_type="text/event-stream"`, so the browser receives events progressively instead of waiting for the whole response.
7. **Fallback behavior:** if the API key is missing or a Gemini call fails, `call_llm()` returns a deterministic fallback string. The demo still works end-to-end — you just won't get "real" AI text.

### 6.8 Backend Tests

Tests live in `backend/tests/test_app.py` and are written with `pytest` + FastAPI's `TestClient`. See [Running Tests](#9-running-tests).

---

## 7. End-to-End Flow (Step by Step)

Here is the complete user experience, from typing a prompt to seeing a diagram:

1. **Open the app** — start the backend (`uvicorn app:app --reload --port 8000`) and the frontend (`pnpm dev`), then visit `http://localhost:5173`.
2. **Enter a prompt** — for example _"Design a secure multi-tenant SaaS platform for analytics"_.
3. **Click "Generate architecture"** — the frontend resets the panels and sends a POST request to `/design/stream`.
4. **Watch the agent stream** — the backend starts the LangGraph workflow and streams events. The left panel updates live:
   - "Preparing Gemini architect agent"
   - "Drafting services, data flows, and boundaries"
   - "Validating resilience and security tradeoffs"
   - "Architecture diagram generated successfully"
5. **See the diagram** — when the workflow finishes, the SVG diagram appears on the right panel with the system title, component boxes, connecting lines, a summary bar, and a service count.
6. **Read the Swagger docs** (optional) — visit `http://localhost:8000/docs` to explore and test the API directly.

---

## 8. Configuration (Environment Variables)

The backend reads configuration from environment variables via `python-dotenv`. Create a `.env` file in the `backend/` folder (copy from `backend/.env.example`):

```
GEMINI_API_KEY=your_gemini_api_key_here
```

| Variable         | Required | Description                                                  |
| ---------------- | -------- | ------------------------------------------------------------ |
| `GEMINI_API_KEY` | No*      | Your Google Gemini API key. If missing, the backend uses mock fallback responses. |

\* Not strictly required — the app runs without it, but you need it for real AI-generated designs.

---

## 9. Running Tests

```bash
cd backend
python -m pip install pytest httpx          # ensure test dependencies are installed
python -m pytest tests/ -v                  # run all tests
```

The test suite covers:

- `/health` returns `{"status": "ok"}`.
- `/design/stream` returns a stream and includes architect/reviewer/diagram content.
- The SVG diagram changes based on the prompt (SaaS vs IoT) and contains the expected component nodes.

---

## 10. Troubleshooting & FAQ

**Q: I see "Gemini call failed..." messages — is it broken?**
No. That message means either no `GEMINI_API_KEY` is set, or Gemini is unavailable (quota/connectivity). The app is working in fallback mode. Add a valid key to `backend/.env` and restart the backend.

**Q: The frontend can't reach the backend.**
Make sure the backend is running on port `8000` (`uvicorn app:app --reload --port 8000`). If you changed the port, update the URL inside `frontend/src/App.tsx` (the `fetch` call).

**Q: `docker compose up` fails because `.env` is missing.**
Copy `backend/.env.example` to `backend/.env` first (see [Section 6.5](#65-running-the-backend-docker-compose)).

**Q: `pnpm` is not recognized.**
Install it globally with `npm install -g pnpm` or enable Corepack (`corepack enable`).

**Q: Port 8000 is already in use.**
Run the backend on another port: `uvicorn app:app --reload --port 8001`, and update the frontend fetch URL to match.

**Q: The diagram looks generic / not exactly my system.**
The diagram is generated by keyword-based heuristics and is meant to be a starting sketch, not a perfect blueprint. The text plan from the agents contains the real detail.

---

## 11. Notes & Roadmap

Current state / notes:

- The workflow simulates streaming with a short `asyncio.sleep` between nodes, making the process visible in the UI.
- The architecture diagram is generated with a deterministic SVG builder, so it always renders — even offline.
- CORS is wide open (`allow_origins=["*"]`) for local development; tighten it before deploying to production.

Possible next steps:

- Add a Docker setup for the frontend and a root-level `docker-compose.yml` to run both services together.
- Persist designs in a database and add history/search.
- Add streaming token-by-token output of the actual plan text (not just status updates).
- Add authentication and rate limiting for production use.

---

## 12. License

This project is for learning and demonstration purposes. Check with the repository owner for licensing terms before using it in commercial products.
