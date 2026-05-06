import { useState } from "react"
import { useMutation } from "@tanstack/react-query"
import { motion } from "framer-motion"
import { Globe, Link2, Search, FileText, Code2, Sparkles } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { AnimatedCard } from "@/components/shared/AnimatedCard"
import { createCrawlJob } from "@/services/api"

export function CrawlerPage() {
  const [mode, setMode] = useState<'url' | 'title'>('url')
  const [url, setUrl] = useState('')
  const [title, setTitle] = useState('')
  const [projectId, setProjectId] = useState('')
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [jsHooks, setJsHooks] = useState('')
  const [screenshotFallback, setScreenshotFallback] = useState(true)
  const [autoTranslate, setAutoTranslate] = useState(false)

  const crawlMutation = useMutation({
    mutationFn: createCrawlJob,
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    crawlMutation.mutate({
      project_id: projectId,
      url: mode === 'url' ? url : undefined,
      title: mode === 'title' ? title : undefined,
      use_js_hooks: !!jsHooks,
      hook_script: jsHooks,
      auto_translate: autoTranslate,
    })
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <motion.h1
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-3xl font-bold flex items-center gap-2"
      >
        <Globe className="h-6 w-6" />
        Web Crawler
      </motion.h1>

      <AnimatedCard>
        {/* Mode Toggle */}
        <div className="flex gap-2 mb-6 p-1 bg-muted rounded-lg w-fit">
          <Button
            variant={mode === 'url' ? 'secondary' : 'ghost'}
            size="sm"
            onClick={() => setMode('url')}
          >
            <Link2 className="h-4 w-4 mr-2" />
            Import by URL
          </Button>
          <Button
            variant={mode === 'title' ? 'secondary' : 'ghost'}
            size="sm"
            onClick={() => setMode('title')}
          >
            <Search className="h-4 w-4 mr-2" />
            Import by Title
          </Button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'url' ? (
            <div>
              <label className="text-sm font-medium mb-2 block">URL</label>
              <Input
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com/article"
                type="url"
              />
            </div>
          ) : (
            <div>
              <label className="text-sm font-medium mb-2 block">Title / Search Query</label>
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Enter novel title or search query"
              />
            </div>
          )}

          <div>
            <label className="text-sm font-medium mb-2 block">Project ID</label>
            <Input
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              placeholder="Select a project"
            />
          </div>

          {/* Advanced Options */}
          <div>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => setShowAdvanced(!showAdvanced)}
            >
              <Code2 className="h-4 w-4 mr-2" />
              {showAdvanced ? 'Hide' : 'Show'} Advanced Options
            </Button>

            {showAdvanced && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                className="mt-4 space-y-4 border rounded-lg p-4 bg-muted/30"
              >
                <div>
                  <label className="text-sm font-medium mb-2 block">JavaScript Hooks</label>
                  <Textarea
                    value={jsHooks}
                    onChange={(e) => setJsHooks(e.target.value)}
                    placeholder="// Custom JS to run on page load\nasync function onPageLoad(page) {\n  // ...\n}"
                    rows={6}
                    className="font-mono text-sm"
                  />
                </div>

                <div className="flex items-center gap-4">
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={screenshotFallback}
                      onChange={(e) => setScreenshotFallback(e.target.checked)}
                    />
                    Screenshot Fallback
                  </label>
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={autoTranslate}
                      onChange={(e) => setAutoTranslate(e.target.checked)}
                    />
                    Auto-translate after crawl
                  </label>
                </div>
              </motion.div>
            )}
          </div>

          <Button
            type="submit"
            disabled={crawlMutation.isPending}
            className="w-full"
          >
            <Sparkles className="mr-2 h-4 w-4" />
            {crawlMutation.isPending ? "Starting Crawl..." : "Start Crawl"}
          </Button>
        </form>
      </AnimatedCard>

      {/* Recent Crawls */}
      <AnimatedCard>
        <h2 className="text-lg font-semibold mb-4">Recent Crawls</h2>
        <div className="space-y-3">
          <div className="flex items-center justify-between p-3 rounded-lg border border-border/50">
            <div className="flex items-center gap-3">
              <FileText className="h-5 w-5 text-muted-foreground" />
              <div>
                <p className="font-medium text-sm">example.com/article</p>
                <p className="text-xs text-muted-foreground">Completed 2 hours ago</p>
              </div>
            </div>
            <span className="text-xs px-2 py-1 rounded-full bg-green-50 text-green-600">Done</span>
          </div>
        </div>
      </AnimatedCard>
    </div>
  )
}
