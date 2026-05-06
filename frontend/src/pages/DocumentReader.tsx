import { useState, useRef, useCallback, useEffect, useMemo, memo } from "react"
import { useParams, Link, useNavigate } from "react-router-dom"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { motion, AnimatePresence } from "framer-motion"
import { ArrowLeft, Languages, PanelLeftClose, PanelLeftOpen, PanelRightClose, PanelRightOpen, CheckCircle, AlertTriangle, ExternalLink, Play, Zap } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { FloatingToolbar } from "@/components/shared/FloatingToolbar"
import { BilingualView } from "@/components/shared/BilingualView"
import { useDocumentView } from "@/hooks/useDocumentView"
import {
  getDocument,
  listSections,
  translateDocument,
  translateSection,
  research,
  summarize,
  explainFormula,
  semanticSearch,
  keywordSearch,
} from "@/services/api"
import type { DocumentSection, TocEntry } from "@/types"

// ---------------------------------------------------------------------------
// Performance constants
// ---------------------------------------------------------------------------
const LARGE_DOC_THRESHOLD = 100
const INTERSECTION_MARGIN = "800px"

// ---------------------------------------------------------------------------
// Memoized section card with lazy content rendering
// ---------------------------------------------------------------------------
interface SectionCardProps {
  section: DocumentSection
  index: number
  isLargeDoc: boolean
  visibleSet: Set<string>
  setSectionRef: (id: string, el: HTMLDivElement | null) => void
  bilingualView: string
  activeTab: 'original' | 'translated'
  setActiveTab: (tab: 'original' | 'translated') => void
  onTranslate: (sectionId: string) => void
  isTranslating: boolean
  currentTranslateId?: string
}

const SectionCard = memo(function SectionCard({
  section,
  index,
  isLargeDoc,
  visibleSet,
  setSectionRef,
  bilingualView,
  activeTab,
  setActiveTab,
  onTranslate,
  isTranslating,
  currentTranslateId,
}: SectionCardProps) {
  const meta = section.metadata_json as Record<string, unknown> | undefined
  const title = meta?.heading_title
    ? String(meta.heading_title)
    : (section.content_original?.split('\n')[0] || '').slice(0, 60)
  const level = (meta?.heading_level as number) || 0
  const isTranslated = !!section.content_translated
  const isHeading = section.section_type === 'heading'
  const isVisible = !isLargeDoc || visibleSet.has(section.id)

  const cardBody = (
    <Card className={`overflow-hidden ${isHeading ? 'border-l-4 border-l-primary' : ''}`}>
      <CardContent className="p-0">
        {/* Section Header */}
        <div className="flex items-center justify-between px-4 py-2 bg-muted/40 border-b border-border/50">
          <div className="flex items-center gap-2 min-w-0">
            <span className="text-xs font-mono text-muted-foreground shrink-0">
              {section.section_order}
            </span>
            <h3
              className="text-sm font-semibold truncate"
              style={{ paddingLeft: `${(level - 1) * 12}px` }}
            >
              {title}
            </h3>

          </div>
          <div className="flex items-center gap-1 shrink-0">
            {isTranslated ? (
              <Badge variant="outline" className="text-[10px] h-5 text-green-600 border-green-200">
                Translated
              </Badge>
            ) : (
              <Button
                variant="ghost"
                size="sm"
                className="h-7 text-xs gap-1"
                onClick={() => onTranslate(section.id)}
                disabled={isTranslating && currentTranslateId === section.id}
              >
                <Play className="h-3 w-3" />
                Translate
              </Button>
            )}
          </div>
        </div>

        {/* Section Content — lazy-rendered for large docs */}
        {isVisible ? (
          <div className="p-4">
            {bilingualView === 'tabs' ? (
              <BilingualView
                original={section.content_original}
                translated={section.content_translated}
                view="tabs"
                activeTab={activeTab}
                onTabChange={setActiveTab}
              />
            ) : (
              <BilingualView
                original={section.content_original}
                translated={section.content_translated}
                view={bilingualView as 'side-by-side' | 'stacked' | 'tabs' | 'interleaved'}
              />
            )}
          </div>
        ) : (
          <div className="px-4 py-6 text-center text-sm text-muted-foreground">
            <span className="inline-block w-4 h-4 border-2 border-muted-foreground/30 border-t-primary rounded-full animate-spin mr-2" />
            Loading content…
          </div>
        )}
      </CardContent>
    </Card>
  )

  if (isLargeDoc) {
    return (
      <div
        ref={(el) => setSectionRef(section.id, el)}
        data-section-id={section.id}
      >
        {cardBody}
      </div>
    )
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: Math.min(index * 0.03, 0.5) }}
    >
      {cardBody}
    </motion.div>
  )
})

export function DocumentReader() {
  const { documentId } = useParams<{ documentId: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const contentRef = useRef<HTMLDivElement>(null)
  const [selection, setSelection] = useState<{ text: string; sectionId?: string } | null>(null)
  const [showToolbar, setShowToolbar] = useState(false)
  const [toolbarPos, setToolbarPos] = useState({ x: 0, y: 0 })
  const [agentResult, setAgentResult] = useState<unknown>(null)
  const [translateTask, setTranslateTask] = useState<{ id: string; status: string } | null>(null)

  const {
    bilingualView,
    activeTab,
    showSectionNav,
    showAgentPanel,
    setBilingualView,
    setActiveTab,
    toggleSectionNav,
    toggleAgentPanel,
  } = useDocumentView()

  const { data: docData } = useQuery({
    queryKey: ["document", documentId],
    queryFn: () => getDocument(documentId!).then((r) => r.data),
    enabled: !!documentId,
  })

  const { data: sectionsData } = useQuery({
    queryKey: ["sections", documentId],
    queryFn: () => listSections(documentId!).then((r) => r.data),
    enabled: !!documentId,
  })

  const translateMutation = useMutation({
    mutationFn: () => translateDocument(documentId!),
    onSuccess: (response) => {
      queryClient.invalidateQueries({ queryKey: ["sections", documentId] })
      setTranslateTask({ id: response.data.task_id, status: response.data.status })
    },
    onError: () => {
      setTranslateTask({ id: "", status: "error" })
    },
  })

  const sectionTranslateMutation = useMutation({
    mutationFn: ({ sectionId }: { sectionId: string }) => translateSection(sectionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sections", documentId] })
    },
  })

  const handleMouseUp = useCallback(() => {
    const sel = window.getSelection()
    if (sel && sel.toString().trim().length > 0) {
      const text = sel.toString()
      const range = sel.getRangeAt(0)
      const rect = range.getBoundingClientRect()
      setSelection({ text, sectionId: undefined })
      setToolbarPos({ x: rect.left + rect.width / 2, y: rect.top - 50 })
      setShowToolbar(true)
    } else {
      setShowToolbar(false)
    }
  }, [])

  const handleAgentAction = async (action: string) => {
    if (!selection || !documentId) return
    setShowToolbar(false)
    setAgentResult({ loading: true })

    try {
      let result
      switch (action) {
        case "research":
          result = await research({ document_id: documentId, selected_text: selection.text })
          break
        case "summarize":
          result = await summarize({ document_id: documentId, selected_text: selection.text })
          break
        case "formula":
          result = await explainFormula({ document_id: documentId, selected_text: selection.text })
          break
        case "semantic":
          result = await semanticSearch({ query: selection.text, document_id: documentId })
          break
        case "keyword":
          result = await keywordSearch({ query: selection.text, document_id: documentId })
          break
        default:
          result = { data: { result: "Unknown action" } }
      }
      setAgentResult(result.data)
    } catch (error) {
      setAgentResult({ error: String(error) })
    }
  }

  const sections = sectionsData?.items || []
  const document = docData
  const isLargeDoc = sections.length > LARGE_DOC_THRESHOLD

  const getSectionTitle = (section: DocumentSection) => {
    const meta = section.metadata_json as Record<string, unknown> | undefined
    if (meta?.heading_title) return String(meta.heading_title)
    const firstLine = section.content_original?.split('\n')[0] || ''
    return firstLine.length > 60 ? firstLine.slice(0, 60) + '...' : firstLine
  }

  const getSectionLevel = (section: DocumentSection) => {
    const meta = section.metadata_json as Record<string, unknown> | undefined
    return (meta?.heading_level as number) || 0
  }

  // ---------------------------------------------------------------------------
  // Intersection Observer for lazy content rendering
  // ---------------------------------------------------------------------------
  const [visibleSet, setVisibleSet] = useState<Set<string>>(new Set())
  const sectionRefs = useRef<Map<string, HTMLDivElement>>(new Map())

  // Initialize all sections as visible once loaded — prevents stuck "Loading" state
  useEffect(() => {
    if (sections.length > 0) {
      setVisibleSet(new Set(sections.map((s) => s.id)))
    }
  }, [sections.length])

  useEffect(() => {
    if (!isLargeDoc) return
    const observer = new IntersectionObserver(
      (entries) => {
        setVisibleSet((prev) => {
          const next = new Set(prev)
          entries.forEach((entry) => {
            const id = entry.target.getAttribute('data-section-id')
            if (!id) return
            if (entry.isIntersecting) {
              next.add(id)
            }
          })
          return next
        })
      },
      { rootMargin: INTERSECTION_MARGIN }
    )

    sectionRefs.current.forEach((el) => observer.observe(el))
    return () => observer.disconnect()
  }, [isLargeDoc, sections.length])

  const setSectionRef = useCallback((id: string, el: HTMLDivElement | null) => {
    if (el) {
      sectionRefs.current.set(id, el)
    } else {
      sectionRefs.current.delete(id)
    }
  }, [])

  // ---------------------------------------------------------------------------
  // Sidebar: use document TOC when available, otherwise headings
  // ---------------------------------------------------------------------------
  const [navSearch, setNavSearch] = useState("")
  const hasToc = document?.toc_json && document.toc_json.length > 0

  const navItems = useMemo(() => {
    // If the document has an extracted TOC, use it directly
    if (hasToc) {
      let items: TocEntry[] = document!.toc_json!
      if (navSearch.trim()) {
        const q = navSearch.toLowerCase()
        items = items.filter((t) => t.title.toLowerCase().includes(q))
      }
      return { type: 'toc' as const, items }
    }
    // Fallback: heading-based navigation
    let items = sections
    if (isLargeDoc) {
      items = sections.filter((s) => getSectionLevel(s) > 0 || s.section_type === 'toc')
    }
    if (navSearch.trim()) {
      const q = navSearch.toLowerCase()
      items = items.filter((s) => getSectionTitle(s).toLowerCase().includes(q))
    }
    return { type: 'sections' as const, items }
  }, [sections, isLargeDoc, navSearch, hasToc, document])

  const scrollToSection = (sectionId: string) => {
    const el = sectionRefs.current.get(sectionId)
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }

  const scrollToTocEntry = (tocEntry: TocEntry) => {
    // Try to find the section by mapped section_order first
    if (tocEntry.section_order != null) {
      const target = sections.find((s) => s.section_order === tocEntry.section_order)
      if (target) {
        scrollToSection(target.id)
        return
      }
    }
    // Fallback: find by title similarity
    const target = sections.find((s) => {
      const title = getSectionTitle(s)
      return title.toLowerCase().includes(tocEntry.title.toLowerCase()) ||
             tocEntry.title.toLowerCase().includes(title.toLowerCase())
    })
    if (target) {
      scrollToSection(target.id)
    }
  }

  const handleTranslateSection = useCallback((sectionId: string) => {
    sectionTranslateMutation.mutate({ sectionId })
  }, [sectionTranslateMutation])

  return (
    <div className="h-[calc(100vh-7rem)] flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between mb-6 shrink-0">
        <div className="flex items-center gap-4">
          <Link to={`/projects/${document?.project_id}`}>
            <Button variant="ghost" size="icon" className="h-8 w-8">
              <ArrowLeft className="h-4 w-4" />
            </Button>
          </Link>
          <div>
            <h1 className="text-2xl font-bold">{document?.filename}</h1>
            <p className="text-sm text-muted-foreground">
              {sections.length} sections • {document?.status}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            onClick={() => translateMutation.mutate()}
            disabled={translateMutation.isPending}
            size="sm"
          >
            <Languages className="mr-2 h-4 w-4" />
            {translateMutation.isPending ? "Queuing..." : "Translate All"}
          </Button>
        </div>
      </div>

      {/* Large Document Performance Notice */}
      {isLargeDoc && (
        <div className="mb-4 p-2 rounded-md bg-amber-50 border border-amber-200 text-xs flex items-center gap-2 text-amber-700">
          <Zap className="h-3.5 w-3.5" />
          <span>
            Large document mode: animations disabled, content loads as you scroll, sidebar shows headings only.
          </span>
        </div>
      )}

      {/* Translate Status Banner */}
      <AnimatePresence>
        {translateTask && translateTask.status !== "error" && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="mb-4 p-3 rounded-md bg-blue-50 border border-blue-200 text-sm flex items-center justify-between"
          >
            <div className="flex items-center gap-2 text-blue-700">
              <CheckCircle className="h-4 w-4" />
              <span>
                Translation queued — Task{" "}
                <button
                  className="font-mono text-xs underline hover:text-blue-900"
                  onClick={() => navigate(`/tasks?highlight=${translateTask.id}`)}
                >
                  {translateTask.id}
                </button>
              </span>
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="ghost"
                size="sm"
                className="h-7 text-xs"
                onClick={() => navigate(`/tasks?highlight=${translateTask.id}`)}
              >
                <ExternalLink className="h-3 w-3 mr-1" />
                View Task
              </Button>
              <button
                className="text-blue-400 hover:text-blue-600"
                onClick={() => setTranslateTask(null)}
              >
                ×
              </button>
            </div>
          </motion.div>
        )}
        {translateTask && translateTask.status === "error" && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="mb-4 p-3 rounded-md bg-red-50 border border-red-200 text-sm flex items-center justify-between"
          >
            <div className="flex items-center gap-2 text-red-700">
              <AlertTriangle className="h-4 w-4" />
              <span>Failed to queue translation. Please try again.</span>
            </div>
            <button
              className="text-red-400 hover:text-red-600"
              onClick={() => setTranslateTask(null)}
            >
              ×
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Content Area */}
      <div className="flex flex-1 gap-6 overflow-hidden">
        {/* Section Navigation (Workspace mode) */}
        <AnimatePresence>
          {showSectionNav && (
            <motion.div
              initial={{ width: 0, opacity: 0 }}
              animate={{ width: 260, opacity: 1 }}
              exit={{ width: 0, opacity: 0 }}
              transition={{ duration: 0.3 }}
              className="shrink-0 overflow-auto flex flex-col"
            >
              <div className="mb-2">
                <p className="text-xs font-medium text-muted-foreground mb-1">
                  {hasToc ? 'Table of Contents' : `Sections ${isLargeDoc ? '(headings only)' : ''}`}
                </p>
                <Input
                  placeholder={hasToc ? "Search TOC…" : "Search sections…"}
                  value={navSearch}
                  onChange={(e) => setNavSearch(e.target.value)}
                  className="h-7 text-xs"
                />
              </div>
              <div className="space-y-0.5 flex-1 overflow-auto">
                {navItems.type === 'toc' ? (
                  navItems.items.map((entry: TocEntry, idx: number) => (
                    <button
                      key={`${entry.title}-${idx}`}
                      onClick={() => scrollToTocEntry(entry)}
                      className="w-full text-left px-2 py-1 text-sm rounded-md hover:bg-muted transition-colors truncate"
                      style={{ paddingLeft: `${8 + (entry.level - 1) * 10}px` }}
                      title={entry.title}
                    >
                      <span className="text-xs">{entry.title}</span>
                    </button>
                  ))
                ) : (
                  navItems.items.map((section: DocumentSection) => {
                    const level = getSectionLevel(section)
                    const title = getSectionTitle(section)
                    return (
                      <button
                        key={section.id}
                        onClick={() => scrollToSection(section.id)}
                        className="w-full text-left px-2 py-1 text-sm rounded-md hover:bg-muted transition-colors truncate"
                        style={{ paddingLeft: `${8 + (level - 1) * 10}px` }}
                        title={title}
                      >
                        <span className="text-muted-foreground mr-1 text-[10px]">{section.section_order}.</span>
                        <span className="text-xs">{title}</span>
                      </button>
                    )
                  })
                )}
                {navItems.items.length === 0 && (
                  <p className="text-xs text-muted-foreground px-2 py-4 text-center">
                    {hasToc ? 'No matching TOC entries' : 'No matching sections'}
                  </p>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Document Content */}
        <div className="flex-1 overflow-auto" ref={contentRef} onMouseUp={handleMouseUp}>
          <div className="space-y-4">
            {sections.map((section, index) => (
              <SectionCard
                key={section.id}
                section={section}
                index={index}
                isLargeDoc={isLargeDoc}
                visibleSet={visibleSet}
                setSectionRef={setSectionRef}
                bilingualView={bilingualView}
                activeTab={activeTab}
                setActiveTab={setActiveTab}
                onTranslate={handleTranslateSection}
                isTranslating={sectionTranslateMutation.isPending}
                currentTranslateId={sectionTranslateMutation.variables?.sectionId}
              />
            ))}
          </div>
        </div>

        {/* Agent Panel (Workspace mode) */}
        <AnimatePresence>
          {showAgentPanel && (
            <motion.div
              initial={{ width: 0, opacity: 0 }}
              animate={{ width: 320, opacity: 1 }}
              exit={{ width: 0, opacity: 0 }}
              transition={{ duration: 0.3 }}
              className="shrink-0 border-l bg-card overflow-auto"
            >
              <div className="p-4">
                <h3 className="font-semibold mb-4">Agent Panel</h3>
                {agentResult && typeof agentResult === 'object' && 'loading' in agentResult ? (
                  <p className="text-muted-foreground">Processing...</p>
                ) : agentResult ? (
                  <div className="whitespace-pre-wrap text-sm">
                    {JSON.stringify(agentResult, null, 2)}
                  </div>
                ) : (
                  <p className="text-muted-foreground text-sm">Select text and choose an action to see results here.</p>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Workspace Controls */}
      {
        <div className="flex items-center gap-2 mt-4 shrink-0">
          <Button variant="outline" size="sm" onClick={toggleSectionNav}>
            {showSectionNav ? <PanelLeftClose className="h-4 w-4 mr-1" /> : <PanelLeftOpen className="h-4 w-4 mr-1" />}
            Sections
          </Button>
          <Button variant="outline" size="sm" onClick={toggleAgentPanel}>
            {showAgentPanel ? <PanelRightClose className="h-4 w-4 mr-1" /> : <PanelRightOpen className="h-4 w-4 mr-1" />}
            Agent Panel
          </Button>
        </div>
      }

      {/* Floating Toolbar */}
      <FloatingToolbar
        isVisible={showToolbar}
        position={toolbarPos}
        onAction={handleAgentAction}
      />
    </div>
  )
}
