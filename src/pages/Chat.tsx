import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { supabase } from "@/integrations/supabase/client";
import { useAuth } from "@/hooks/useAuth";
import { runResearch, type ToolCall } from "@/lib/api";
import { Sidebar } from "@/components/chat/Sidebar";
import { MessageBubble, type ChatMessage } from "@/components/chat/MessageBubble";
import { ChatInput } from "@/components/chat/ChatInput";
import { Button } from "@/components/ui/button";
import { Menu, Sparkles } from "lucide-react";
import { toast } from "sonner";

const SUGGESTIONS = [
  "What are the latest developments in AI?",
  "Explain quantum computing in simple terms",
  "Compare React vs Vue in 2026",
  "Summarize today's tech news",
];

const Chat = () => {
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    document.title = "Research Agent — Chat";
  }, []);

  useEffect(() => {
    if (!authLoading && !user) navigate("/auth", { replace: true });
  }, [user, authLoading, navigate]);

  // Load messages when conversation changes
  useEffect(() => {
    if (!activeId) { setMessages([]); return; }
    (async () => {
      const { data, error } = await supabase
        .from("messages")
        .select("*")
        .eq("conversation_id", activeId)
        .order("created_at", { ascending: true });
      if (error) { toast.error("Failed to load messages"); return; }
      setMessages((data || []).map(m => ({
        id: m.id,
        role: m.role as ChatMessage["role"],
        content: m.content,
        opportunities: (m.metadata as { opportunities?: import("@/lib/api").Opportunity[] })?.opportunities || [],
        toolCalls: (m.tool_calls as unknown as ToolCall[]) || [],
        runId: m.run_id || undefined,
        queryType: m.query_type || undefined,
        responseStyle: m.response_style || undefined,
        toolsUsed: (m.metadata as { tools_used?: string[] })?.tools_used,
      })));
    })();
  }, [activeId]);

  // Auto-scroll
  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const ensureConversation = async (firstQuery: string): Promise<string> => {
    if (activeId) return activeId;
    const title = firstQuery.length > 50 ? firstQuery.slice(0, 50) + "…" : firstQuery;
    const { data, error } = await supabase
      .from("conversations")
      .insert({ user_id: user!.id, title })
      .select()
      .single();
    if (error || !data) throw new Error("Failed to create conversation");
    setActiveId(data.id);
    setRefreshKey(k => k + 1);
    return data.id;
  };

  const handleSubmit = async () => {
    const query = input.trim();
    if (!query || !user) return;
    setInput("");
    setBusy(true);

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: query,
    };
    const pendingMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "assistant",
      content: "",
      pending: true,
    };
    setMessages(m => [...m, userMsg, pendingMsg]);

    try {
      const convId = await ensureConversation(query);

      // Save user message
      await supabase.from("messages").insert({
        conversation_id: convId,
        user_id: user.id,
        role: "user",
        content: query,
      });

      // Build history (exclude the pending msg)
      const history = messages
        .filter(m => !m.pending)
        .map(m => ({ role: m.role, content: m.content }));

      const res = await runResearch({
        query,
        conversation_id: convId,
        history,
      });

      // Save assistant message
      const { data: saved } = await supabase
        .from("messages")
        .insert({
          conversation_id: convId,
          user_id: user.id,
          role: "assistant",
          content: res.answer,
          tool_calls: (res.tool_calls || []) as unknown as never,
          query_type: res.query_type || null,
          response_style: res.response_style || null,
          run_id: res.run_id,
          metadata: { tools_used: res.tools_used || [], opportunities: res.opportunities || [] } as unknown as never,
        })
        .select()
        .single();

      // Bump conversation updated_at
      await supabase.from("conversations").update({ updated_at: new Date().toISOString() }).eq("id", convId);

      setMessages(m => m.map(msg => msg.id === pendingMsg.id ? {
        id: saved?.id || pendingMsg.id,
        role: "assistant" as const,
        content: res.answer,
        opportunities: res.opportunities || [],
        toolCalls: res.tool_calls || [],
        runId: res.run_id,
        queryType: res.query_type,
        responseStyle: res.response_style,
        toolsUsed: res.tools_used,
        query,
      } : msg));
      setRefreshKey(k => k + 1);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Request failed";
      toast.error(msg);
      setMessages(m => m.map(x => x.id === pendingMsg.id ? {
        ...x,
        pending: false,
        content: `⚠️ ${msg}\n\nMake sure your FastAPI backend is running at \`${import.meta.env.VITE_API_URL || "http://localhost:8000"}\`.`,
      } : x));
    } finally {
      setBusy(false);
    }
  };

  if (authLoading) {
    return <div className="min-h-screen flex items-center justify-center bg-background">Loading…</div>;
  }
  if (!user) return null;

  return (
    <div className="h-screen flex bg-background overflow-hidden">
      <Sidebar
        activeId={activeId}
        onSelect={setActiveId}
        refreshKey={refreshKey}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <main className="flex-1 flex flex-col min-w-0">
        <header className="flex items-center gap-2 px-4 py-2.5 border-b md:hidden">
          <Button variant="ghost" size="icon" onClick={() => setSidebarOpen(true)}>
            <Menu className="h-5 w-5" />
          </Button>
          <h1 className="text-sm font-medium">Research Agent</h1>
        </header>

        <div ref={scrollRef} className="flex-1 overflow-y-auto">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center px-4 py-12 text-center">
              <div className="h-12 w-12 rounded-2xl bg-primary text-primary-foreground flex items-center justify-center mb-4">
                <Sparkles className="h-6 w-6" />
              </div>
              <h2 className="text-2xl font-semibold mb-2">How can I help you today?</h2>
              <p className="text-muted-foreground mb-8 max-w-md">
                Ask anything — I'll plan, search the web when needed, and explain.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-w-2xl w-full">
                {SUGGESTIONS.map(s => (
                  <button
                    key={s}
                    onClick={() => setInput(s)}
                    className="text-left text-sm p-3 rounded-xl border hover:bg-accent transition-colors"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="divide-y divide-border">
              {messages.map(m => <MessageBubble key={m.id} message={m} />)}
            </div>
          )}
        </div>

        <ChatInput value={input} onChange={setInput} onSubmit={handleSubmit} disabled={busy} />
      </main>
    </div>
  );
};

export default Chat;
