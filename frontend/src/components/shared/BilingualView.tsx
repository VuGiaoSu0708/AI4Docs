import { motion } from 'framer-motion'
import type { ReactNode } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeRaw from 'rehype-raw'
import { cn } from '@/lib/utils'
import { KaTeXBlock } from './KaTeXBlock'

interface BilingualViewProps {
  original: string | null | undefined
  translated: string | null | undefined
  view: 'side-by-side' | 'stacked' | 'tabs' | 'interleaved'
  activeTab?: 'original' | 'translated'
  onTabChange?: (tab: 'original' | 'translated') => void
}

// Custom components for react-markdown with rehype-raw
const markdownComponents = {
  p: ({ children, ...props }: React.HTMLAttributes<HTMLParagraphElement> & { children?: ReactNode }) => (
    <p className="text-sm leading-relaxed mb-2" {...props}>{children}</p>
  ),
  h1: ({ children, ...props }: React.HTMLAttributes<HTMLHeadingElement> & { children?: ReactNode }) => (
    <h1 className="text-lg font-bold mt-4 mb-2" {...props}>{children}</h1>
  ),
  h2: ({ children, ...props }: React.HTMLAttributes<HTMLHeadingElement> & { children?: ReactNode }) => (
    <h2 className="text-base font-bold mt-3 mb-2" {...props}>{children}</h2>
  ),
  h3: ({ children, ...props }: React.HTMLAttributes<HTMLHeadingElement> & { children?: ReactNode }) => (
    <h3 className="text-sm font-bold mt-3 mb-1" {...props}>{children}</h3>
  ),
  h4: ({ children, ...props }: React.HTMLAttributes<HTMLHeadingElement> & { children?: ReactNode }) => (
    <h4 className="text-sm font-semibold mt-2 mb-1" {...props}>{children}</h4>
  ),
  ul: ({ children, ...props }: React.HTMLAttributes<HTMLUListElement> & { children?: ReactNode }) => (
    <ul className="list-disc pl-5 mb-2 text-sm" {...props}>{children}</ul>
  ),
  ol: ({ children, ...props }: React.HTMLAttributes<HTMLOListElement> & { children?: ReactNode }) => (
    <ol className="list-decimal pl-5 mb-2 text-sm" {...props}>{children}</ol>
  ),
  li: ({ children, ...props }: React.HTMLAttributes<HTMLLIElement> & { children?: ReactNode }) => (
    <li className="mb-1" {...props}>{children}</li>
  ),
  code: ({ children, className, ...props }: React.HTMLAttributes<HTMLElement> & { className?: string; children?: ReactNode }) => (
    <code className={cn("bg-muted px-1 py-0.5 rounded text-xs font-mono", className)} {...props}>{children}</code>
  ),
  pre: ({ children, ...props }: React.HTMLAttributes<HTMLPreElement> & { children?: ReactNode }) => (
    <pre className="bg-muted p-3 rounded overflow-auto mb-2 text-xs" {...props}>{children}</pre>
  ),
  blockquote: ({ children, ...props }: React.HTMLAttributes<HTMLQuoteElement> & { children?: ReactNode }) => (
    <blockquote className="border-l-4 border-muted-foreground pl-3 italic text-sm mb-2" {...props}>{children}</blockquote>
  ),
  table: ({ children, ...props }: React.HTMLAttributes<HTMLTableElement> & { children?: ReactNode }) => (
    <table className="w-full text-sm border-collapse mb-2" {...props}>{children}</table>
  ),
  thead: ({ children, ...props }: React.HTMLAttributes<HTMLTableSectionElement> & { children?: ReactNode }) => (
    <thead className="bg-muted" {...props}>{children}</thead>
  ),
  th: ({ children, ...props }: React.HTMLAttributes<HTMLTableCellElement> & { children?: ReactNode }) => (
    <th className="border px-2 py-1 text-left font-semibold" {...props}>{children}</th>
  ),
  td: ({ children, ...props }: React.HTMLAttributes<HTMLTableCellElement> & { children?: ReactNode }) => (
    <td className="border px-2 py-1" {...props}>{children}</td>
  ),
  a: ({ children, ...props }: React.AnchorHTMLAttributes<HTMLAnchorElement> & { children?: ReactNode }) => (
    <a className="text-blue-600 underline" {...props}>{children}</a>
  ),
  img: ({ src, alt, ...props }: React.ImgHTMLAttributes<HTMLImageElement>) => (
    <img src={src} alt={alt} className="max-w-full rounded border my-2" {...props} />
  ),
  // HTML tags from marker-pdf renderer
  sup: ({ children, ...props }: React.HTMLAttributes<HTMLElement> & { children?: ReactNode }) => (
    <sup className="text-xs" {...props}>{children}</sup>
  ),
  sub: ({ children, ...props }: React.HTMLAttributes<HTMLElement> & { children?: ReactNode }) => (
    <sub className="text-xs" {...props}>{children}</sub>
  ),
  i: ({ children, ...props }: React.HTMLAttributes<HTMLElement> & { children?: ReactNode }) => (
    <i className="italic" {...props}>{children}</i>
  ),
  b: ({ children, ...props }: React.HTMLAttributes<HTMLElement> & { children?: ReactNode }) => (
    <b className="font-semibold" {...props}>{children}</b>
  ),
  // Math tags — render LaTeX with KaTeX
  math: ({ display, children }: { display?: string; children?: ReactNode }) => {
    const latex = typeof children === 'string' ? children : ''
    return <KaTeXBlock latex={latex} displayMode={display === 'block'} />
  },
}

interface Segment {
  type: 'text' | 'math' | 'inlineMath'
  content: string
}

function splitContent(content: string): Segment[] {
  const segments: Segment[] = []
  // Split by display math $$...$$ and inline math $...$
  // Use a regex that captures delimiters to know which is which
  const regex = /(\$\$[\s\S]*?\$\$|\$[^\s$][\s\S]*?[^\s$]\$)/g
  let lastIndex = 0
  let match: RegExpExecArray | null

  while ((match = regex.exec(content)) !== null) {
    // Add text before match
    if (match.index > lastIndex) {
      segments.push({
        type: 'text',
        content: content.slice(lastIndex, match.index),
      })
    }

    const raw = match[1]
    if (raw.startsWith('$$')) {
      segments.push({
        type: 'math',
        content: raw.slice(2, -2).trim(),
      })
    } else {
      segments.push({
        type: 'inlineMath',
        content: raw.slice(1, -1).trim(),
      })
    }

    lastIndex = regex.lastIndex
  }

  // Add remaining text
  if (lastIndex < content.length) {
    segments.push({ type: 'text', content: content.slice(lastIndex) })
  }

  return segments
}

function HtmlContent({ content }: { content: string }) {
  const segments = splitContent(content)

  return (
    <>
      {segments.map((seg, i) => {
        if (seg.type === 'math') {
          return <KaTeXBlock key={i} latex={seg.content} displayMode />
        }
        if (seg.type === 'inlineMath') {
          return <KaTeXBlock key={i} latex={seg.content} displayMode={false} />
        }
        return (
          <ReactMarkdown
            key={i}
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[rehypeRaw]}
            components={markdownComponents}
          >
            {seg.content}
          </ReactMarkdown>
        )
      })}
    </>
  )
}

export function BilingualView({
  original,
  translated,
  view,
  activeTab = 'original',
  onTabChange,
}: BilingualViewProps) {
  if (view === 'side-by-side') {
    return (
      <div className="grid grid-cols-2 gap-4">
        <div className="rounded-lg border border-border/50 bg-muted/30 p-4">
          <p className="text-xs font-medium text-muted-foreground mb-2">Original</p>
          <div className="text-sm leading-relaxed">
            {original ? <HtmlContent content={original} /> : '[No original text]'}
          </div>
        </div>
        <div className="rounded-lg border border-border/50 bg-accent/5 p-4">
          <p className="text-xs font-medium text-accent mb-2">Translated</p>
          <div className="text-sm leading-relaxed">
            {translated ? <HtmlContent content={translated} /> : '[Not translated]'}
          </div>
        </div>
      </div>
    )
  }

  if (view === 'stacked') {
    return (
      <div className="space-y-4">
        <div className="rounded-lg border border-border/50 bg-muted/30 p-4">
          <p className="text-xs font-medium text-muted-foreground mb-2">Original</p>
          <div className="text-sm leading-relaxed">
            {original ? <HtmlContent content={original} /> : '[No original text]'}
          </div>
        </div>
        <div className="rounded-lg border border-border/50 bg-accent/5 p-4">
          <p className="text-xs font-medium text-accent mb-2">Translated</p>
          <div className="text-sm leading-relaxed">
            {translated ? <HtmlContent content={translated} /> : '[Not translated]'}
          </div>
        </div>
      </div>
    )
  }

  if (view === 'tabs') {
    return (
      <div>
        <div className="flex gap-2 mb-4 border-b border-border">
          <button
            onClick={() => onTabChange?.('original')}
            className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeTab === 'original'
                ? 'border-accent text-accent'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}
          >
            Original
          </button>
          <button
            onClick={() => onTabChange?.('translated')}
            className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeTab === 'translated'
                ? 'border-accent text-accent'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}
          >
            Translated
          </button>
        </div>
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 5 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.15 }}
          className="rounded-lg border border-border/50 p-4"
        >
          <div className="text-sm leading-relaxed">
            {activeTab === 'original'
              ? (original ? <HtmlContent content={original} /> : '[No original text]')
              : (translated ? <HtmlContent content={translated} /> : '[Not translated]')}
          </div>
        </motion.div>
      </div>
    )
  }

  // interleaved
  return (
    <div className="space-y-4">
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="rounded-lg border-l-3 border-l-muted-foreground bg-muted/20 p-4"
      >
        <p className="text-xs font-medium text-muted-foreground mb-1">Original</p>
        <div className="text-sm leading-relaxed">
          {original ? <HtmlContent content={original} /> : '[No original text]'}
        </div>
      </motion.div>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.1 }}
        className="rounded-lg border-l-3 border-l-accent bg-accent/5 p-4"
      >
        <p className="text-xs font-medium text-accent mb-1">Translated</p>
        <div className="text-sm leading-relaxed">
          {translated ? <HtmlContent content={translated} /> : '[Not translated]'}
        </div>
      </motion.div>
    </div>
  )
}
