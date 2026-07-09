import { Component } from "react";
import type { ErrorInfo, ReactNode } from "react";
import { AlertTriangle } from "lucide-react";
import { Button } from "./Button";

interface Props { children: ReactNode; fallback?: ReactNode; }
interface State { hasError: boolean; error: Error | null; }

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) { super(props); this.state = { hasError: false, error: null }; }
  static getDerivedStateFromError(error: Error): State { return { hasError: true, error }; }
  componentDidCatch(error: Error, errorInfo: ErrorInfo): void { console.error("ErrorBoundary caught:", error, errorInfo); }
  render(): ReactNode {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback;
      return (
        <div className="flex flex-col items-center justify-center p-8 text-center">
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-appleLg bg-amber-50">
            <AlertTriangle className="h-7 w-7 text-amber-500" />
          </div>
          <h2 className="text-[15px] font-semibold text-text-primary mb-2">出现了一些问题</h2>
          <p className="text-[13px] text-text-secondary mb-4 max-w-md">{this.state.error?.message}</p>
          <Button variant="secondary" onClick={() => this.setState({ hasError: false, error: null })}>重试</Button>
        </div>
      );
    }
    return this.props.children;
  }
}
