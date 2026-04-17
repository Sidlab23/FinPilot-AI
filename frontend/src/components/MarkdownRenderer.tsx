import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function MarkdownRenderer({ content }: { content: string }) {
  return (
    <div className="prose prose-sm dark:prose-invert max-w-none
      prose-headings:font-bold prose-headings:text-[var(--text)]
      prose-p:text-[var(--muted)] prose-p:leading-relaxed
      prose-code:bg-[var(--bg)] prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded prose-code:text-brand-500
      prose-pre:bg-[var(--bg)] prose-pre:border prose-pre:rounded-xl
      prose-strong:text-[var(--text)]
      prose-ul:text-[var(--muted)] prose-ol:text-[var(--muted)]
      prose-blockquote:border-brand-500 prose-blockquote:text-[var(--muted)]
      prose-a:text-brand-500 prose-a:no-underline hover:prose-a:underline">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
    </div>
  );
}
