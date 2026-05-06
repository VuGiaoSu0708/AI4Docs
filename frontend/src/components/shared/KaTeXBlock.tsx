import { useMemo } from 'react'
import katex from 'katex'
import 'katex/dist/katex.min.css'

interface KaTeXBlockProps {
  latex: string
  displayMode?: boolean
}

export function KaTeXBlock({ latex, displayMode = true }: KaTeXBlockProps) {
  const html = useMemo(() => {
    try {
      return katex.renderToString(latex, {
        throwOnError: false,
        displayMode,
        trust: true,
        strict: false,
      })
    } catch {
      return `<code class="text-xs text-red-600">${latex}</code>`
    }
  }, [latex, displayMode])

  if (displayMode) {
    return (
      <div
        className="my-3 overflow-x-auto"
        dangerouslySetInnerHTML={{ __html: html }}
      />
    )
  }

  return (
    <span
      className="inline"
      dangerouslySetInnerHTML={{ __html: html }}
    />
  )
}
