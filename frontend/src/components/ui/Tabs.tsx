import { cn } from "@/utils/cn";

interface Tab {
  id: string;
  label: string;
  count?: number;
}

interface TabsProps {
  tabs: Tab[];
  activeTab: string;
  onTabChange: (id: string) => void;
  className?: string;
}

export function Tabs({ tabs, activeTab, onTabChange, className }: TabsProps) {
  const handleKeyDown = (e: React.KeyboardEvent, currentIndex: number) => {
    let newIndex = currentIndex;
    if (e.key === "ArrowRight" || e.key === "ArrowDown") { e.preventDefault(); newIndex = (currentIndex + 1) % tabs.length; }
    else if (e.key === "ArrowLeft" || e.key === "ArrowUp") { e.preventDefault(); newIndex = (currentIndex - 1 + tabs.length) % tabs.length; }
    else if (e.key === "Home") { e.preventDefault(); newIndex = 0; }
    else if (e.key === "End") { e.preventDefault(); newIndex = tabs.length - 1; }
    else { return; }
    const targetTab = tabs[newIndex];
    if (targetTab) onTabChange(targetTab.id);
  };

  return (
    <div className={cn("flex items-center gap-1 border-b border-border", className)} role="tablist">
      {tabs.map((tab, index) => {
        const isActive = activeTab === tab.id;
        return (
          <button
            key={tab.id}
            role="tab"
            aria-selected={isActive}
            tabIndex={isActive ? 0 : -1}
            className={cn(
              "relative px-4 py-2.5 text-[14px] font-medium transition-colors rounded-t-md",
              isActive
                ? "text-text-primary"
                : "text-text-secondary hover:text-text-primary"
            )}
            onClick={() => onTabChange(tab.id)}
            onKeyDown={(e) => handleKeyDown(e, index)}
          >
            {tab.label}
            {tab.count !== undefined && (
              <span className={cn(
                "ml-1.5 rounded-full px-1.5 py-0.5 text-[10px] font-medium",
                isActive ? "bg-accent/10 text-accent" : "bg-bg-tertiary text-text-secondary"
              )}>{tab.count}</span>
            )}
            {isActive && <span className="absolute bottom-0 left-2 right-2 h-0.5 rounded-full bg-accent" />}
          </button>
        );
      })}
    </div>
  );
}
