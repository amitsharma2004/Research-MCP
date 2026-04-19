import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { User, Sparkles, ExternalLink, TrendingUp, Clock, ChevronRight, Target } from "lucide-react";
import { cn } from "@/lib/utils";
import { ToolCallCard } from "./ToolCallCard";
import { FeedbackWidget } from "./FeedbackWidget";
import type { ToolCall, Opportunity } from "@/lib/api";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  opportunities?: Opportunity[];
  toolCalls?: ToolCall[];
  runId?: string;
  queryType?: string;
  responseStyle?: string;
  toolsUsed?: string[];
  pending?: boolean;
  query?: string;
}

function formatMarketSize(usd?: number): string {
  if (!usd) return "";
  if (usd >= 1_000_000_000) return `$${(usd / 1_000_000_000).toFixed(1)}B`;
  if (usd >= 1_000_000) return `$${(usd / 1_000_000).toFixed(0)}M`;
  return `$${usd.toLocaleString()}`;
}

const competitionColor: Record<string, string> = {
  low: "text-green-400 bg-green-400/10",
  medium: "text-yellow-400 bg-yellow-400/10",
  high: "text-red-400 bg-red-400/10",
};

function OpportunityCard({ opp, index }: { opp: Opportunity; index: number }) {
  return (
    <div className="rounded-xl border border-border bg-card p-4 space-y-3">
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-muted-foreground bg-muted rounded-full px-2 py-0.5">
            #{index + 1}
          </span>
          <h3 className="font-semibold text-sm text-foreground">{opp.title}</h3>
        </div>
        {opp.confidence_score !== undefined && (
          <span className="shrink-0 text-xs font-medium text-primary bg-primary/10 rounded-full px-2 py-0.5">
            {Math.round(opp.confidence_score * 100)}% confidence
          </span>
        )}
      </div>

      {/* Description */}
      <p className="text-sm text-muted-foreground leading-relaxed">{opp.description}</p>

      {/* Stats row */}
      <div className="flex flex-wrap gap-3 text-xs">
        {opp.market_size_usd && (
          <div className="flex items-center gap-1 text-foreground">
            <TrendingUp className="h-3.5 w-3.5 text-primary" />
            <span className="font-medium">{formatMarketSize(opp.market_size_usd)}</span>
            <span className="text-muted-foreground">market</span>
          </div>
        )}
        {opp.competition_level && (
          <div className={cn("flex items-center gap-1 rounded-full px-2 py-0.5 font-medium", competitionColor[opp.competition_level])}>
            <Target className="h-3 w-3" />
            {opp.competition_level} competition
          </div>
        )}
        {opp.time_to_launch_weeks && (
          <div className="flex items-center gap-1 text-muted-foreground">
            <Clock className="h-3.5 w-3.5" />
            {opp.time_to_launch_weeks}w to launch
          </div>
        )}
      </div>

      {/* Next actions */}
      {opp.next_actions && opp.next_actions.length > 0 && (
        <div className="space-y-1">
          <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Next Steps</p>
          <ul className="space-y-1">
            {opp.next_actions.map((action, i) => (
              <li key={i} className="flex items-start gap-1.5 text-xs text-foreground">
                <ChevronRight className="h-3.5 w-3.5 mt-0.5 shrink-0 text-primary" />
                {action}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Sources */}
      {opp.sources && opp.sources.length > 0 && (
        <div className="space-y-1 pt-1 border-t border-border">
          <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Sources</p>
          <div className="flex flex-wrap gap-1.5">
            {opp.sources.map((src, i) => {
              let hostname = src;
              try { hostname = new URL(src).hostname.replace("www.", ""); } catch {}
              return (
                <a
                  key={i}
                  href={src}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1 text-xs text-primary hover:underline"
                >
                  <ExternalLink className="h-3 w-3" />
                  {hostname}
                </a>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

export const MessageBubble = ({ message }: { message: ChatMessage }) => {
  const isUser = message.role === "user";
  const hasOpportunities = !isUser && message.opportunities && message.opportunities.length > 0;

  return (
    <div className={cn("py-6 px-4 md:px-6 animate-fade-in", isUser ? "bg-chat-user" : "bg-chat-assistant")}>
      <div className="max-w-3xl mx-auto flex gap-3 md:gap-4">
        <div className={cn(
          "shrink-0 h-8 w-8 rounded-full flex items-center justify-center",
          isUser ? "bg-foreground text-background" : "bg-primary text-primary-foreground"
        )}>
          {isUser ? <User className="h-4 w-4" /> : <Sparkles className="h-4 w-4" />}
        </div>

        <div className="flex-1 min-w-0 space-y-3">
          {message.toolCalls && message.toolCalls.length > 0 && (
            <div className="space-y-1.5">
              {message.toolCalls.map((c, i) => <ToolCallCard key={i} call={c} />)}
            </div>
          )}

          {message.pending ? (
            <div className="flex gap-1 items-center h-6">
              <span className="typing-dot h-2 w-2 rounded-full bg-muted-foreground" />
              <span className="typing-dot h-2 w-2 rounded-full bg-muted-foreground" />
              <span className="typing-dot h-2 w-2 rounded-full bg-muted-foreground" />
            </div>
          ) : hasOpportunities ? (
            <div className="space-y-3">
              {/* Summary text on top */}
              {message.content && (
                <div className="prose-chat text-[15px] text-foreground break-words">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
                </div>
              )}
              {/* Opportunity cards */}
              <div className="space-y-3">
                {message.opportunities!.map((opp, i) => (
                  <OpportunityCard key={i} opp={opp} index={i} />
                ))}
              </div>
            </div>
          ) : (
            <div className="prose-chat text-[15px] text-foreground break-words">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </div>
          )}

          {!isUser && !message.pending && message.runId && (
            <div className="pt-1">
              <FeedbackWidget
                runId={message.runId}
                query={message.query || ""}
                queryType={message.queryType}
                responseStyle={message.responseStyle}
                toolsUsed={message.toolsUsed}
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
