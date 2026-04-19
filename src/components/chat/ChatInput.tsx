import { useRef, KeyboardEvent } from "react";
import { Send, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";

interface Props {
  value: string;
  onChange: (v: string) => void;
  onSubmit: () => void;
  disabled?: boolean;
}

export const ChatInput = ({ value, onChange, onSubmit, disabled }: Props) => {
  const ref = useRef<HTMLTextAreaElement>(null);

  const handleKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (value.trim() && !disabled) onSubmit();
    }
  };

  const autoResize = (el: HTMLTextAreaElement) => {
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 200) + "px";
  };

  return (
    <div className="border-t bg-background px-4 py-3 md:px-6 md:py-4">
      <div className="max-w-3xl mx-auto">
        <div className="relative flex items-end gap-2 rounded-2xl border bg-background shadow-sm focus-within:ring-2 focus-within:ring-ring focus-within:ring-offset-0 transition">
          <textarea
            ref={ref}
            value={value}
            onChange={(e) => { onChange(e.target.value); autoResize(e.target); }}
            onKeyDown={handleKey}
            placeholder="Ask anything…"
            rows={1}
            disabled={disabled}
            className="flex-1 resize-none bg-transparent px-4 py-3 text-[15px] outline-none placeholder:text-muted-foreground max-h-[200px]"
          />
          <Button
            size="icon"
            className="m-1.5 h-8 w-8 shrink-0 rounded-lg"
            disabled={!value.trim() || disabled}
            onClick={onSubmit}
          >
            {disabled ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
          </Button>
        </div>
        <p className="text-[11px] text-muted-foreground text-center mt-2">
          Research Agent can make mistakes. Verify important info.
        </p>
      </div>
    </div>
  );
};
