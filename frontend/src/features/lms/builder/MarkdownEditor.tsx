import { Bold, Code2, Heading2, Italic, Link2, List, ListOrdered } from "lucide-react";
import * as React from "react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/form-controls";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";

interface Edit {
  value: string;
  start: number;
  end: number;
}

/** Wrap the selection (or insert a placeholder) with `before`/`after`. */
function wrap(value: string, s: number, e: number, before: string, after: string, placeholder: string): Edit {
  const selected = value.slice(s, e) || placeholder;
  const next = value.slice(0, s) + before + selected + after + value.slice(e);
  return { value: next, start: s + before.length, end: s + before.length + selected.length };
}

/** Prefix every selected line (or the current line) with `prefix` (a function for numbering). */
function prefixLines(value: string, s: number, e: number, prefix: (i: number) => string): Edit {
  const lineStart = value.lastIndexOf("\n", s - 1) + 1;
  const nl = value.indexOf("\n", e);
  const lineEnd = nl === -1 ? value.length : nl;
  const block = value.slice(lineStart, lineEnd) || "item";
  const out = block
    .split("\n")
    .map((line, i) => prefix(i) + line)
    .join("\n");
  return { value: value.slice(0, lineStart) + out + value.slice(lineEnd), start: lineStart, end: lineStart + out.length };
}

export function MarkdownEditor({
  value, onChange, disabled, id = "lesson-body", maxLength = 100_000,
}: { value: string; onChange: (v: string) => void; disabled?: boolean; id?: string; maxLength?: number }) {
  const ref = React.useRef<HTMLTextAreaElement>(null);

  const apply = (make: (v: string, s: number, e: number) => Edit) => {
    const el = ref.current;
    if (!el || disabled) return;
    const edit = make(value, el.selectionStart, el.selectionEnd);
    onChange(edit.value);
    requestAnimationFrame(() => {
      el.focus();
      el.setSelectionRange(edit.start, edit.end);
    });
  };

  const tools: { label: string; icon: React.ReactNode; run: () => void }[] = [
    { label: "Heading", icon: <Heading2 />, run: () => apply((v, s, e) => prefixLines(v, s, e, () => "## ")) },
    { label: "Bold", icon: <Bold />, run: () => apply((v, s, e) => wrap(v, s, e, "**", "**", "bold text")) },
    { label: "Italic", icon: <Italic />, run: () => apply((v, s, e) => wrap(v, s, e, "_", "_", "italic text")) },
    { label: "Bulleted list", icon: <List />, run: () => apply((v, s, e) => prefixLines(v, s, e, () => "- ")) },
    { label: "Numbered list", icon: <ListOrdered />, run: () => apply((v, s, e) => prefixLines(v, s, e, (i) => `${i + 1}. `)) },
    { label: "Link", icon: <Link2 />, run: () => apply((v, s, e) => wrap(v, s, e, "[", "](https://)", "link text")) },
    { label: "Code block", icon: <Code2 />, run: () => apply((v, s, e) => wrap(v, s, e, "\n```\n", "\n```\n", "code")) },
  ];

  return (
    <Tabs defaultValue="write" className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <TabsList>
          <TabsTrigger value="write">Write</TabsTrigger>
          <TabsTrigger value="preview">Preview</TabsTrigger>
        </TabsList>
        <span className="text-xs text-muted-foreground" aria-live="polite">
          {value.length.toLocaleString()} / {maxLength.toLocaleString()}
        </span>
      </div>
      <TabsContent value="write" className="space-y-2">
        <div className="flex flex-wrap gap-1" role="toolbar" aria-label="Formatting">
          {tools.map((t) => (
            <Button
              key={t.label}
              type="button"
              variant="outline"
              size="icon"
              className="size-8"
              title={t.label}
              aria-label={t.label}
              disabled={disabled}
              onClick={t.run}
            >
              {t.icon}
            </Button>
          ))}
        </div>
        <Textarea
          id={id}
          ref={ref}
          value={value}
          disabled={disabled}
          maxLength={maxLength}
          spellCheck
          className="min-h-72 font-mono text-[13px] leading-relaxed"
          placeholder="Write the lesson in Markdown: headings, lists, links and code blocks are supported."
          onChange={(e) => onChange(e.target.value)}
        />
      </TabsContent>
      <TabsContent value="preview" className="min-h-72 rounded-md border border-border bg-card p-4">
        <MarkdownView source={value} />
      </TabsContent>
    </Tabs>
  );
}
