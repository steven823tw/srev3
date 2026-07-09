import { useState, useEffect, useRef, useCallback } from "react";
import { cn } from "@/utils/cn";
import { Search, Server, Bell, MessageSquare, LayoutDashboard, Activity, Terminal, Ticket, Globe, Workflow } from "lucide-react";

interface CommandItem {
  id: string; label: string; description: string; icon: React.ReactNode;
  action: () => void; category: "导航" | "资源" | "操作";
}

interface CommandPaletteProps {
  isOpen: boolean; onClose: () => void; onNavigate: (path: string) => void;
}

export function CommandPalette({ isOpen, onClose, onNavigate }: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLDivElement>(null);

  const commands: CommandItem[] = [
    { id: "nav-chat", label: "智能助手", description: "AI 助理对话界面", icon: <MessageSquare size={16} />, action: () => { onNavigate("/chat"); onClose(); }, category: "导航" },
    { id: "nav-dashboard", label: "仪表盘", description: "系统总览与关键指标", icon: <LayoutDashboard size={16} />, action: () => { onNavigate("/dashboard"); onClose(); }, category: "导航" },
    { id: "nav-resources", label: "资源管理", description: "管理虚拟机、物理机、存储", icon: <Server size={16} />, action: () => { onNavigate("/resources"); onClose(); }, category: "导航" },
    { id: "nav-alerts", label: "告警中心", description: "查看和处理告警", icon: <Bell size={16} />, action: () => { onNavigate("/alerts"); onClose(); }, category: "导航" },
    { id: "nav-tickets", label: "工单", description: "工单看板", icon: <Ticket size={16} />, action: () => { onNavigate("/tickets"); onClose(); }, category: "导航" },
    { id: "nav-scenarios", label: "剧本编排", description: "查看与执行剧本", icon: <Workflow size={16} />, action: () => { onNavigate("/scenarios"); onClose(); }, category: "导航" },
    { id: "nav-ops", label: "操作记录", description: "查看所有操作", icon: <Terminal size={16} />, action: () => { onNavigate("/operations"); onClose(); }, category: "导航" },
    { id: "nav-platforms", label: "平台", description: "管理对接平台", icon: <Globe size={16} />, action: () => { onNavigate("/platforms"); onClose(); }, category: "导航" },
    { id: "action-diagnose", label: "故障诊断", description: "启动诊断流程", icon: <Activity size={16} />, action: () => { onNavigate("/chat"); onClose(); }, category: "操作" },
  ];

  const filteredCommands = commands.filter((cmd) =>
    cmd.label.toLowerCase().includes(query.toLowerCase()) ||
    cmd.description.toLowerCase().includes(query.toLowerCase())
  );

  const groupedCommands = filteredCommands.reduce((acc, cmd) => {
    if (!acc[cmd.category]) acc[cmd.category] = [];
    acc[cmd.category]!.push(cmd);
    return acc;
  }, {} as Record<string, CommandItem[]>);

  useEffect(() => {
    if (isOpen) { setQuery(""); setSelectedIndex(0); setTimeout(() => inputRef.current?.focus(), 50); }
  }, [isOpen]);

  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    switch (e.key) {
      case "ArrowDown": e.preventDefault(); setSelectedIndex((p) => Math.min(p + 1, filteredCommands.length - 1)); break;
      case "ArrowUp": e.preventDefault(); setSelectedIndex((p) => Math.max(p - 1, 0)); break;
      case "Enter": e.preventDefault(); filteredCommands[selectedIndex]?.action(); break;
      case "Escape": e.preventDefault(); onClose(); break;
    }
  }, [filteredCommands, selectedIndex, onClose]);

  useEffect(() => {
    const list = listRef.current;
    if (list) {
      const selected = list.children[selectedIndex] as HTMLElement;
      selected?.scrollIntoView({ block: "nearest" });
    }
  }, [selectedIndex]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[20vh] animate-fade-in" onClick={onClose}>
      <div className="absolute inset-0 bg-black/30 backdrop-blur-sm" />
      <div className="relative w-full max-w-lg rounded-appleXl border border-border bg-bg-secondary shadow-xl animate-scale-in" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center gap-3 border-b border-border px-4 py-3">
          <Search size={16} className="text-text-secondary" />
          <input
            ref={inputRef} type="text" value={query}
            onChange={(e) => { setQuery(e.target.value); setSelectedIndex(0); }}
            onKeyDown={handleKeyDown}
            placeholder="搜索命令、资源、页面..."
            className="flex-1 bg-transparent text-[14px] text-text-primary outline-none placeholder:text-text-tertiary"
          />
          <kbd className="rounded border border-border bg-bg-tertiary px-1.5 py-0.5 text-[10px] text-text-secondary">ESC</kbd>
        </div>
        <div ref={listRef} className="max-h-80 overflow-y-auto p-2">
          {Object.entries(groupedCommands).map(([category, items]) => (
            <div key={category} className="mb-2">
              <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-text-tertiary">{category}</div>
              {items.map((cmd) => {
                const globalIndex = filteredCommands.indexOf(cmd);
                return (
                  <button
                    key={cmd.id}
                    className={cn(
                      "flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-[13px] transition-colors",
                      globalIndex === selectedIndex ? "bg-accent/10 text-accent" : "text-text-primary hover:bg-bg-tertiary"
                    )}
                    onClick={cmd.action}
                    onMouseEnter={() => setSelectedIndex(globalIndex)}
                  >
                    <span className="flex-shrink-0 text-text-secondary">{cmd.icon}</span>
                    <div className="flex-1 min-w-0">
                      <div className="font-medium">{cmd.label}</div>
                      <div className="text-[11px] text-text-secondary truncate">{cmd.description}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          ))}
          {filteredCommands.length === 0 && (
            <div className="px-3 py-8 text-center text-[13px] text-text-tertiary">
              未找到与「{query}」相关的结果
            </div>
          )}
        </div>
        <div className="flex items-center justify-between border-t border-border px-4 py-2 text-[10px] text-text-tertiary">
          <div className="flex items-center gap-3">
            <span>↑↓ 导航</span>
            <span>↵ 选择</span>
            <span>ESC 关闭</span>
          </div>
          <span>{filteredCommands.length} 个结果</span>
        </div>
      </div>
    </div>
  );
}
