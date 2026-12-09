import * as React from "react";
import ReactMarkdown, { defaultUrlTransform } from "react-markdown";
import rehypeSanitize, { defaultSchema } from "rehype-sanitize";
import remarkGfm from "remark-gfm";
import { cn } from "@/lib/utils";

/**
 * Safe Markdown rendering: raw HTML is NOT parsed (react-markdown never uses innerHTML), the
 * result is additionally filtered by rehype-sanitize, link protocols are restricted by
 * react-markdown's default URL transform and links open in a new tab without referrer.
 *
 * Images: external images are never fetched (shown as text). The only image form that renders is
 * `lms-file:<file id>`, written by the course importer, and only when the screen supplies
 * `imageSource`, which exchanges the id for a short-lived signed URL through the API (so the
 * server re-checks tenant, membership and visibility on every request).
 */
const FILE_IMAGE = /^lms-file:([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/i;
const FILE_IMAGE_GLOBAL = /lms-file:([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/gi;

const SCHEMA = {
  ...defaultSchema,
  protocols: {
    ...defaultSchema.protocols,
    src: [...(defaultSchema.protocols?.src ?? []), "lms-file"],
  },
};

/** File ids of the images a lesson body embeds (the viewer hides them from the materials list). */
export function embeddedImageIds(source: string): Set<string> {
  return new Set([...source.matchAll(FILE_IMAGE_GLOBAL)].map((m) => m[1]!.toLowerCase()));
}

function ImagePlaceholder({ alt }: { alt?: string }) {
  return <span className="italic text-muted-foreground">[image{alt ? `: ${alt}` : ""}]</span>;
}

function LessonImage({
  fileId, alt, imageSource,
}: { fileId: string; alt?: string; imageSource: (fileId: string) => Promise<string> }) {
  const [url, setUrl] = React.useState<string | null>(null);
  const [failed, setFailed] = React.useState(false);
  const retried = React.useRef(false);
  const sourceRef = React.useRef(imageSource); // a new function identity must not refetch
  sourceRef.current = imageSource;
  const load = React.useCallback(() => {
    sourceRef.current(fileId).then(setUrl, () => setFailed(true));
  }, [fileId]);
  React.useEffect(() => {
    retried.current = false;
    setUrl(null);
    setFailed(false);
    load();
  }, [load]);
  if (failed) return <ImagePlaceholder alt={alt} />;
  if (!url) return <span className="my-3 block h-24 animate-pulse rounded-md bg-muted" aria-busy />;
  return (
    <img
      src={url}
      alt={alt ?? ""}
      loading="lazy"
      className="my-3 h-auto max-w-full rounded-md border border-border"
      onError={() => {
        // the signed URL is short-lived: ask for a fresh one once (e.g. after a long pause)
        if (retried.current) return setFailed(true);
        retried.current = true;
        load();
      }}
    />
  );
}

export function MarkdownView({
  source, className, imageSource,
}: {
  source: string;
  className?: string;
  /** Exchanges a file id for a signed URL; without it, images stay text placeholders. */
  imageSource?: (fileId: string) => Promise<string>;
}) {
  if (!source.trim()) {
    return <p className={cn("text-sm text-muted-foreground", className)}>Nothing to show yet.</p>;
  }
  return (
    <div
      className={cn(
        "max-w-none break-words text-sm leading-relaxed text-foreground",
        "[&_h1]:mb-3 [&_h1]:mt-5 [&_h1]:text-2xl [&_h1]:font-semibold",
        "[&_h2]:mb-2 [&_h2]:mt-5 [&_h2]:text-xl [&_h2]:font-semibold",
        "[&_h3]:mb-2 [&_h3]:mt-4 [&_h3]:text-lg [&_h3]:font-semibold",
        "[&_h4]:mb-1 [&_h4]:mt-3 [&_h4]:font-semibold",
        "[&_p]:my-3 [&_ul]:my-3 [&_ul]:list-disc [&_ul]:pl-6 [&_ol]:my-3 [&_ol]:list-decimal [&_ol]:pl-6 [&_li]:my-1",
        "[&_a]:text-primary [&_a]:underline [&_a]:underline-offset-2",
        "[&_blockquote]:my-3 [&_blockquote]:border-l-4 [&_blockquote]:border-border [&_blockquote]:pl-4 [&_blockquote]:text-muted-foreground",
        "[&_code]:rounded [&_code]:bg-muted [&_code]:px-1 [&_code]:py-0.5 [&_code]:font-mono [&_code]:text-[0.85em]",
        "[&_pre]:my-3 [&_pre]:overflow-x-auto [&_pre]:rounded-md [&_pre]:border [&_pre]:border-border [&_pre]:bg-muted [&_pre]:p-3",
        "[&_pre_code]:bg-transparent [&_pre_code]:p-0",
        "[&_table]:my-3 [&_table]:w-full [&_table]:border-collapse [&_th]:border [&_th]:border-border [&_th]:bg-muted [&_th]:px-2 [&_th]:py-1 [&_th]:text-left [&_td]:border [&_td]:border-border [&_td]:px-2 [&_td]:py-1",
        "[&_hr]:my-4 [&_hr]:border-border",
        className,
      )}
    >
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[[rehypeSanitize, SCHEMA]]}
        // `lms-file:` survives only for images (the anchor component below drops any other use)
        urlTransform={(url, key) => (key === "src" && FILE_IMAGE.test(url) ? url : defaultUrlTransform(url))}
        components={{
          a: ({ href, children }) => (
            <a href={href?.startsWith("lms-file:") ? undefined : href} target="_blank" rel="noopener noreferrer nofollow">
              {children}
            </a>
          ),
          img: ({ src, alt }) => {
            const match = typeof src === "string" ? FILE_IMAGE.exec(src) : null;
            return match && imageSource
              ? <LessonImage fileId={match[1]!.toLowerCase()} alt={alt} imageSource={imageSource} />
              : <ImagePlaceholder alt={alt} />;
          },
        }}
      >
        {source}
      </ReactMarkdown>
    </div>
  );
}
