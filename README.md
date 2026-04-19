# Research MCP — AI-Powered Research Agent

A full-stack AI research assistant that takes a natural language query, runs it through a multi-tool agent pipeline (web search, vector retrieval, reasoning), and returns structured insights with market opportunities, sources, and actionable next steps — all rendered in a clean chat UI.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Browser (React)                       │
│                                                             │
│  ┌──────────┐   ┌────────────────┐   ┌───────────────────┐ │
│  │  Sidebar  │   │   Chat UI      │   │  Opportunity Cards│ │
│  │(conv list)│   │(MessageBubble) │   │  (sources, steps) │ │
│  └──────────┘   └───────┬────────┘   └───────────────────┘ │
│                          │                                   │
│              ┌───────────▼──────────┐                       │
│              │     useAuth (hook)    │                       │
│              │   Supabase Auth JWT   │                       │
│              └───────────┬──────────┘                       │
└──────────────────────────┼──────────────────────────────────┘
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
  ┌──────────────┐  ┌────────────┐  ┌─────────────────┐
  │   Supabase   │  │  FastAPI   │  │    Supabase DB   │
  │     Auth     │  │  Backend   │  │  (PostgreSQL)    │
  │              │  │ :8000      │  │                  │
  │ - signup     │  │            │  │ - conversations  │
  │ - signin     │  │ POST       │  │ - messages       │
  │ - Google SSO │  │ /research  │  │ - feedback       │
  │ - JWT tokens │  │            │  │ - profiles       │
  └──────────────┘  └─────┬──────┘  └─────────────────┘
                          │
              ┌───────────▼───────────┐
              │    Agent Executor     │
              │   (LangChain / MCP)   │
              │                       │
              │  ┌─────────────────┐  │
              │  │   Tool Router   │  │
              │  └────────┬────────┘  │
              │           │           │
              │  ┌────────┴────────┐  │
              │  │                 │  │
              │  ▼                 ▼  │
              │ Web Search    Vector  │
              │  (Tavily/     Store   │
              │   Serper)   (ChromaDB)│
              └───────────────────────┘
```

---

## Tech Stack

### Frontend
| Layer | Technology |
|---|---|
| Framework | React 18 + TypeScript |
| Build Tool | Vite |
| Styling | Tailwind CSS + shadcn/ui |
| Routing | React Router v6 |
| State | React hooks + TanStack Query |
| Auth | Supabase Auth (email + Google OAuth) |
| Database client | Supabase JS SDK |
| Markdown | react-markdown + remark-gfm |

### Backend
| Layer | Technology |
|---|---|
| API Server | FastAPI (Python) |
| Agent Framework | LangChain / MCP |
| Web Search | Tavily / Serper API |
| Vector Store | ChromaDB |
| LLM | OpenAI GPT-4 / Claude |

### Infrastructure
| Service | Purpose |
|---|---|
| Supabase | Auth, PostgreSQL DB, Row Level Security |
| Supabase RLS | Per-user data isolation |

---

## Features

**Chat Interface**
- Persistent conversation history with sidebar navigation
- Auto-scroll, typing indicator, and optimistic UI updates
- `Shift+Enter` for newlines, `Enter` to send
- Auto-resizing textarea (up to 200px)
- Dark / light mode toggle

**Research Agent**
- Multi-tool agent pipeline — web search + vector retrieval + reasoning
- Expandable tool call cards showing input/output per tool step
- Conversation history passed as context for follow-up queries

**Opportunity Cards**
- Structured output per opportunity: title, description, market size, competition level, confidence score
- Clickable source links with hostname display
- Next action steps with launch timeline

**Auth**
- Email/password signup & signin
- Google OAuth via Supabase
- JWT session persistence in localStorage
- Protected routes — unauthenticated users redirected to `/auth`

**Feedback**
- Thumbs up / down per response
- 1–5 star rating
- Optional correction text for thumbs down
- Stored in Supabase `feedback` table with `run_id` linkage

---

## Database Schema

```sql
profiles        -- auto-created on signup (display_name, avatar_url)
conversations   -- per-user chat sessions (title, updated_at)
messages        -- chat messages (role, content, tool_calls, metadata)
feedback        -- ratings per run_id (rating, correction, tools_used)
```

All tables have Row Level Security — users can only access their own data.

---

## Project Structure

```
src/
├── components/
│   ├── chat/
│   │   ├── ChatInput.tsx       # Auto-resize textarea with send button
│   │   ├── MessageBubble.tsx   # Renders text + opportunity cards
│   │   ├── Sidebar.tsx         # Conversation list + theme + signout
│   │   ├── ToolCallCard.tsx    # Expandable tool step viewer
│   │   └── FeedbackWidget.tsx  # Thumbs + star rating
│   └── ui/                     # shadcn/ui primitives
├── hooks/
│   ├── useAuth.tsx             # Auth context + session management
│   └── useTheme.tsx            # Dark/light mode
├── lib/
│   └── api.ts                  # FastAPI client + TypeScript interfaces
├── pages/
│   ├── Auth.tsx                # Login / signup page
│   └── Chat.tsx                # Main chat page
└── integrations/
    └── supabase/               # Supabase client + generated types
```

---

## Getting Started

### Prerequisites
- Node.js 18+
- Python 3.10+ (for backend)
- Supabase project

### Frontend

```bash
npm install
cp .env.example .env   # add VITE_SUPABASE_URL, VITE_SUPABASE_PUBLISHABLE_KEY, VITE_API_URL
npm run dev            # http://localhost:8080
```

### Backend

```bash
cd research_agent
python -m venv .venv
source .venv/Scripts/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py                  # http://localhost:8000
```

### Environment Variables

```env
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=your-anon-key
VITE_API_URL=http://localhost:8000
```

---

## API Contract

**POST** `/research`

```json
// Request
{
  "query": "What are the best opportunities in AI infrastructure?",
  "conversation_id": "uuid",
  "history": [{ "role": "user", "content": "..." }]
}

// Response
{
  "answer": "Summary text...",
  "opportunities": [
    {
      "title": "GPU Cloud Marketplace",
      "description": "...",
      "market_size_usd": 50000000000,
      "competition_level": "high",
      "confidence_score": 0.82,
      "sources": ["https://..."],
      "time_to_launch_weeks": 24,
      "next_actions": ["Build MVP", "Partner with cloud providers"]
    }
  ],
  "run_id": "uuid",
  "tools_used": ["web_search", "vector_retrieval"]
}
```
