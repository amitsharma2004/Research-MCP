import { useEffect, useState } from "react";
import { supabase } from "@/integrations/supabase/client";
import { useAuth } from "@/hooks/useAuth";
import { useTheme } from "@/hooks/useTheme";
import { Button } from "@/components/ui/button";
import { MessageSquare, Plus, Trash2, LogOut, Moon, Sun, X } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

interface Conversation {
  id: string;
  title: string;
  updated_at: string;
}

interface Props {
  activeId: string | null;
  onSelect: (id: string | null) => void;
  refreshKey: number;
  open: boolean;
  onClose: () => void;
}

export const Sidebar = ({ activeId, onSelect, refreshKey, open, onClose }: Props) => {
  const { user, signOut } = useAuth();
  const { theme, toggle } = useTheme();
  const [convs, setConvs] = useState<Conversation[]>([]);

  useEffect(() => {
    if (!user) return;
    (async () => {
      const { data, error } = await supabase
        .from("conversations")
        .select("id,title,updated_at")
        .order("updated_at", { ascending: false });
      if (!error && data) setConvs(data);
    })();
  }, [user, refreshKey]);

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    const { error } = await supabase.from("conversations").delete().eq("id", id);
    if (error) return toast.error("Failed to delete");
    setConvs(c => c.filter(x => x.id !== id));
    if (activeId === id) onSelect(null);
  };

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-30 bg-black/40 md:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={cn(
          "fixed md:static inset-y-0 left-0 z-40 w-64 bg-sidebar text-sidebar-foreground border-r border-sidebar-border flex flex-col transition-transform",
          open ? "translate-x-0" : "-translate-x-full md:translate-x-0"
        )}
      >
        <div className="p-3 border-b border-sidebar-border flex items-center gap-2">
          <Button
            variant="outline"
            className="flex-1 justify-start gap-2 bg-transparent"
            onClick={() => { onSelect(null); onClose(); }}
          >
            <Plus className="h-4 w-4" /> New chat
          </Button>
          <Button variant="ghost" size="icon" className="md:hidden" onClick={onClose}>
            <X className="h-4 w-4" />
          </Button>
        </div>

        <nav className="flex-1 overflow-y-auto p-2 space-y-0.5">
          {convs.length === 0 && (
            <p className="text-xs text-muted-foreground px-3 py-4 text-center">
              No conversations yet
            </p>
          )}
          {convs.map(c => (
            <button
              key={c.id}
              onClick={() => { onSelect(c.id); onClose(); }}
              className={cn(
                "group w-full flex items-center gap-2 px-3 py-2 text-sm rounded-lg text-left transition-colors",
                activeId === c.id ? "bg-sidebar-active" : "hover:bg-sidebar-hover"
              )}
            >
              <MessageSquare className="h-3.5 w-3.5 shrink-0 opacity-60" />
              <span className="flex-1 truncate">{c.title}</span>
              <Trash2
                onClick={(e) => handleDelete(c.id, e)}
                className="h-3.5 w-3.5 opacity-0 group-hover:opacity-60 hover:!opacity-100 hover:text-destructive transition-opacity"
              />
            </button>
          ))}
        </nav>

        <div className="p-3 border-t border-sidebar-border space-y-1">
          <div className="px-2 py-1.5 text-xs text-muted-foreground truncate">
            {user?.email}
          </div>
          <Button variant="ghost" size="sm" className="w-full justify-start gap-2" onClick={toggle}>
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            {theme === "dark" ? "Light mode" : "Dark mode"}
          </Button>
          <Button variant="ghost" size="sm" className="w-full justify-start gap-2" onClick={signOut}>
            <LogOut className="h-4 w-4" /> Sign out
          </Button>
        </div>
      </aside>
    </>
  );
};
