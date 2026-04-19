import { useState } from "react";
import { ChevronDown, Search, Calculator, Globe, Database, Wrench, CheckCircle2, Loader2, AlertCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ToolCall } from "@/lib/api";

const iconFor = (name: string) => {
  const n = name.toLowerCase();
  if (n.includes("search") || n.includes("web")) return Globe;
  if (n.includes("calc") || n.includes("math")) return Calculator;
  if (n.includes("query") || n.includes("sql") || n.includes("db")) return Database;
  if (n.includes("scrape") || n.includes("fetch")) return Search;
  return Wrench;
};

const labelFor = (name: string) => {
  const n = name.toLowerCase();
  if (n.includes("web_search")) return "Searching the web";
  if (n.includes("calc")) return "Calculating";
  if (n.includes("scrape")) return "Reading page";
  return name;
};

export const ToolCallCard = ({ call }: { call: ToolCall }) => {
  const [open, setOpen] = useState(false);
  const Icon = iconFor(call.name);
  const status = call.status ?? "done";

  return (
    <div className="rounded-lg border border-tool-border bg-tool-bg text-tool-fg text-sm overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-2 px-3 py-2 hover:bg-black/5 dark:hover:bg-white/5 transition-colors text-left"
      >
        <Icon className="h-3.5 w-3.5 shrink-0" />
        <span className="flex-1 font-medium truncate">{labelFor(call.name)}</span>
        {status === "running" && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
        {status === "done" && <CheckCircle2 className="h-3.5 w-3.5 opacity-70" />}
        {status === "error" && <AlertCircle className="h-3.5 w-3.5 text-destructive" />}
        <ChevronDown className={cn("h-3.5 w-3.5 transition-transform", open && "rotate-180")} />
      </button>
      {open && (
        <div className="px-3 pb-3 pt-1 space-y-2 border-t border-tool-border/50">
          {call.input && (
            <div>
              <div className="text-xs uppercase tracking-wide opacity-60 mb-1">Input</div>
              <pre className="text-xs bg-black/5 dark:bg-white/5 rounded p-2 overflow-x-auto">
                {JSON.stringify(call.input, null, 2)}
              </pre>
            </div>
          )}
          {call.output !== undefined && (
            <div>
              <div className="text-xs uppercase tracking-wide opacity-60 mb-1">Output</div>
              <pre className="text-xs bg-black/5 dark:bg-white/5 rounded p-2 overflow-x-auto max-h-48 overflow-y-auto">
                {typeof call.output === "string" ? call.output : JSON.stringify(call.output, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
