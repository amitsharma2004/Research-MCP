import { useState } from "react";
import { ThumbsUp, ThumbsDown, Star, Send, Check } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { supabase } from "@/integrations/supabase/client";
import { useAuth } from "@/hooks/useAuth";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

interface Props {
  runId: string;
  query: string;
  queryType?: string;
  responseStyle?: string;
  toolsUsed?: string[];
}

export const FeedbackWidget = ({ runId, query, queryType, responseStyle, toolsUsed }: Props) => {
  const { user } = useAuth();
  const [stars, setStars] = useState<number | null>(null);
  const [thumb, setThumb] = useState<"up" | "down" | null>(null);
  const [correction, setCorrection] = useState("");
  const [showCorrection, setShowCorrection] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [busy, setBusy] = useState(false);

  const submit = async (rating: number, finalCorrection?: string) => {
    if (!user) return;
    setBusy(true);
    const { error } = await supabase.from("feedback").insert({
      run_id: runId,
      query,
      rating,
      correction: finalCorrection || null,
      query_type: queryType || null,
      response_style: responseStyle || null,
      tools_used: toolsUsed || null,
      user_id: user.id,
    });
    setBusy(false);
    if (error) {
      toast.error("Failed to submit feedback");
      return;
    }
    setSubmitted(true);
    toast.success("Thanks for the feedback!");
  };

  const handleThumb = (kind: "up" | "down") => {
    setThumb(kind);
    if (kind === "up") submit(5);
    else setShowCorrection(true);
  };

  if (submitted) {
    return (
      <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
        <Check className="h-3.5 w-3.5" /> Feedback recorded
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-1">
        <button
          onClick={() => handleThumb("up")}
          disabled={busy || !user}
          className={cn(
            "p-1.5 rounded-md hover:bg-accent transition-colors",
            thumb === "up" && "bg-accent text-foreground"
          )}
          title="Good response"
        >
          <ThumbsUp className="h-3.5 w-3.5" />
        </button>
        <button
          onClick={() => handleThumb("down")}
          disabled={busy || !user}
          className={cn(
            "p-1.5 rounded-md hover:bg-accent transition-colors",
            thumb === "down" && "bg-accent text-foreground"
          )}
          title="Bad response"
        >
          <ThumbsDown className="h-3.5 w-3.5" />
        </button>
        <div className="ml-2 flex items-center gap-0.5">
          {[1, 2, 3, 4, 5].map(n => (
            <button
              key={n}
              onClick={() => { setStars(n); submit(n); }}
              disabled={busy || !user}
              className="p-0.5 hover:scale-110 transition-transform"
              title={`${n} star${n > 1 ? "s" : ""}`}
            >
              <Star className={cn("h-3.5 w-3.5", stars && n <= stars ? "fill-rating text-rating" : "text-muted-foreground")} />
            </button>
          ))}
        </div>
      </div>

      {showCorrection && (
        <div className="space-y-2 animate-fade-in">
          <Textarea
            value={correction}
            onChange={e => setCorrection(e.target.value)}
            placeholder="What should the answer have been? (optional)"
            className="text-sm min-h-[60px]"
          />
          <Button
            size="sm"
            variant="outline"
            disabled={busy}
            onClick={() => submit(thumb === "down" ? 1 : 3, correction)}
          >
            <Send className="h-3 w-3 mr-1.5" /> Submit
          </Button>
        </div>
      )}
    </div>
  );
};
