// FastAPI backend client for the research agent.
// Configure via VITE_API_URL (default: http://localhost:8000)

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export interface ToolCall {
  name: string;
  input?: Record<string, unknown>;
  output?: unknown;
  status?: "running" | "done" | "error";
}

export interface Opportunity {
  title: string;
  description: string;
  market_size_usd?: number;
  competition_level?: "low" | "medium" | "high";
  confidence_score?: number;
  sources?: string[];
  time_to_launch_weeks?: number;
  next_actions?: string[];
}

export interface ResearchResponse {
  answer: string;
  summary?: string;
  opportunities?: Opportunity[];
  run_id?: string;
  query_type?: string;
  response_style?: string;
  tools_used?: string[];
  tool_calls?: ToolCall[];
  metadata?: Record<string, unknown>;
}

export interface ResearchRequest {
  query: string;
  conversation_id?: string;
  history?: Array<{ role: string; content: string }>;
}

export async function runResearch(req: ResearchRequest): Promise<ResearchResponse> {
  const res = await fetch(`${API_URL}/research`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Backend error ${res.status}: ${text || res.statusText}`);
  }
  const data = await res.json();
  // Normalize: use summary as fallback answer
  if (!data.answer && data.summary) {
    data.answer = data.summary;
  }
  return data as ResearchResponse;
}
