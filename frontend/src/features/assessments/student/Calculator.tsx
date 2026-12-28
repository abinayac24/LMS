import * as React from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { CalcError, evaluate, formatResult, type CalcMode } from "./calcEngine";

const BASIC = ["7", "8", "9", "÷", "4", "5", "6", "×", "1", "2", "3", "−", "0", ".", "%", "+"];
const SCI = ["sin(", "cos(", "tan(", "sqrt(", "log(", "ln(", "^", "!", "pi", "e", "(", ")"];

/** On-screen calculator (own parser, no eval). Buttons and keyboard both work. */
export function Calculator({ mode, className }: { mode: Exclude<CalcMode, never>; className?: string }) {
  const [expr, setExpr] = React.useState("");
  const [shown, setShown] = React.useState("0");
  const [error, setError] = React.useState<string | null>(null);
  const [degrees, setDegrees] = React.useState(true);

  const push = (s: string) => {
    setError(null);
    setExpr((e) => (e + s).slice(0, 120));
  };
  const clear = () => { setExpr(""); setShown("0"); setError(null); };
  const back = () => { setError(null); setExpr((e) => e.replace(/(sin\(|cos\(|tan\(|sqrt\(|log\(|ln\(|pi|.)$/, "")); };
  const equals = () => {
    if (!expr.trim()) return;
    try {
      const out = formatResult(evaluate(expr, { mode, degrees }));
      setShown(out);
      setExpr(out);
      setError(null);
    } catch (e) {
      setError(e instanceof CalcError ? e.message : "Error");
    }
  };

  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" || e.key === "=") { e.preventDefault(); equals(); }
    else if (e.key === "Backspace") { e.preventDefault(); back(); }
    else if (e.key === "Escape") { e.preventDefault(); clear(); }
    else if (/^[0-9+\-*/().%^!]$/.test(e.key)) { e.preventDefault(); push(e.key === "*" ? "×" : e.key === "/" ? "÷" : e.key === "-" ? "−" : e.key); }
  };

  const key = (label: string, onClick: () => void, tone = "") => (
    <Button key={label} type="button" size="sm" variant="outline" className={cn("h-9 px-0 font-medium", tone)} onClick={onClick}>
      {label}
    </Button>
  );

  return (
    <div className={cn("w-64 rounded-lg border border-border bg-card p-3 shadow-sm", className)} role="group" aria-label={`${mode} calculator`} onKeyDown={onKey}>
      <div
        tabIndex={0}
        aria-live="polite"
        className="mb-2 min-h-[3.5rem] rounded-md border border-input bg-background px-2 py-1 text-right font-mono focus-visible:outline-2 focus-visible:outline-ring"
      >
        <div className="truncate text-xs text-muted-foreground" aria-label="Expression">{expr || " "}</div>
        <div className={cn("truncate text-xl", error && "text-base text-danger-text")}>{error ?? shown}</div>
      </div>
      {mode === "scientific" && (
        <>
          <div className="mb-1 flex items-center justify-between text-xs text-muted-foreground">
            <span>Angles</span>
            <button type="button" className="rounded px-1.5 py-0.5 font-medium underline-offset-2 hover:underline" onClick={() => setDegrees((d) => !d)} aria-pressed={degrees}>
              {degrees ? "Degrees" : "Radians"}
            </button>
          </div>
          <div className="mb-1 grid grid-cols-4 gap-1">{SCI.map((s) => key(s.replace("(", ""), () => push(s), "text-xs"))}</div>
        </>
      )}
      <div className="grid grid-cols-4 gap-1">
        {BASIC.map((s) => key(s, () => push(s), /[÷×−+]/.test(s) ? "bg-accent text-accent-foreground" : ""))}
        {key("C", clear, "text-danger-text")}
        {key("⌫", back)}
        {key("(", () => push("("), mode === "scientific" ? "hidden" : "")}
        {key("=", equals, "bg-primary text-primary-foreground hover:bg-primary-hover")}
      </div>
    </div>
  );
}
