import { useState, useEffect } from "react"
import { useSearchParams } from "react-router-dom"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { motion, AnimatePresence } from "framer-motion"
import { Pause, X, ListTodo, ChevronDown, ChevronUp, Eye, Copy, CheckCircle, AlertTriangle, FileJson } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { AnimatedCard } from "@/components/shared/AnimatedCard"
import { listTasks, cancelTask, subscribeTaskProgress, getTask } from "@/services/api"
import type { Task } from "@/types"

export function TaskMonitor() {
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const [progressMap, setProgressMap] = useState<Record<string, { percent: number; message: string }>>({})
  const [expandedTasks, setExpandedTasks] = useState<Set<string>>(new Set())
  const [detailTaskId, setDetailTaskId] = useState<string | null>(searchParams.get("highlight"))
  const [copied, setCopied] = useState(false)
  const [copiedJson, setCopiedJson] = useState(false)

  const { data: tasksData, refetch } = useQuery({
    queryKey: ["tasks", "all"],
    queryFn: () => listTasks({ page: 1, page_size: 50 }).then((r) => r.data),
    refetchInterval: 5000,
  })

  const { data: detailTask } = useQuery({
    queryKey: ["task", detailTaskId],
    queryFn: () => getTask(detailTaskId!).then((r) => r.data),
    enabled: !!detailTaskId,
    refetchInterval: detailTaskId ? 3000 : false,
  })

  const cancelMutation = useMutation({
    mutationFn: cancelTask,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["tasks"] }),
  })

  const tasks = tasksData?.items || []
  const runningTasks = tasks.filter((t: Task) => t.status === "running")

  useEffect(() => {
    const unsubscribers: (() => void)[] = []

    runningTasks.forEach((task: Task) => {
      const unsub = subscribeTaskProgress(task.id, (data: unknown) => {
        const d = data as { progress_percent?: number; message?: string; status?: string }
        setProgressMap((prev) => ({
          ...prev,
          [task.id]: {
            percent: d.progress_percent || prev[task.id]?.percent || 0,
            message: d.message || prev[task.id]?.message || "",
          },
        }))
        if (d.status === "completed" || d.status === "failed") {
          refetch()
        }
      })
      unsubscribers.push(unsub)
    })

    return () => {
      unsubscribers.forEach((u) => u())
    }
  }, [runningTasks.map((t: Task) => t.id).join(",")])

  const toggleExpanded = (taskId: string) => {
    setExpandedTasks((prev) => {
      const next = new Set(prev)
      if (next.has(taskId)) {
        next.delete(taskId)
      } else {
        next.add(taskId)
      }
      return next
    })
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "completed": return "bg-green-500"
      case "running": return "bg-blue-500"
      case "failed": return "bg-red-500"
      case "cancelled": return "bg-gray-500"
      default: return "bg-yellow-500"
    }
  }

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  const copyJsonToClipboard = (json: unknown) => {
    navigator.clipboard.writeText(JSON.stringify(json, null, 2))
    setCopiedJson(true)
    setTimeout(() => setCopiedJson(false), 1500)
  }

  const handleOpenDetail = (taskId: string) => {
    setDetailTaskId(taskId)
    // Clear highlight param from URL
    if (searchParams.has("highlight")) {
      const next = new URLSearchParams(searchParams)
      next.delete("highlight")
      setSearchParams(next, { replace: true })
    }
  }

  return (
    <div className="space-y-6">
      <motion.h1
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-3xl font-bold flex items-center gap-2"
      >
        <ListTodo className="h-6 w-6" />
        Task Queue
      </motion.h1>

      {/* Task Detail Dialog */}
      <Dialog open={!!detailTaskId} onOpenChange={() => setDetailTaskId(null)}>
        <DialogContent className="max-w-2xl max-h-[80vh] overflow-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Eye className="h-5 w-5" />
              Task Details
            </DialogTitle>
          </DialogHeader>
          {detailTask ? (
            <div className="space-y-4 text-sm">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="font-medium">ID:</span>
                  <code className="bg-muted px-2 py-0.5 rounded text-xs">{detailTask.id}</code>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-6 w-6"
                    onClick={() => copyToClipboard(detailTask.id)}
                  >
                    {copied ? <CheckCircle className="h-3 w-3 text-green-500" /> : <Copy className="h-3 w-3" />}
                  </Button>
                </div>
                <span className={`text-xs px-2 py-0.5 rounded-full ${
                  detailTask.status === "completed" ? "bg-green-50 text-green-600" :
                  detailTask.status === "running" ? "bg-blue-50 text-blue-600" :
                  detailTask.status === "failed" ? "bg-red-50 text-red-600" :
                  "bg-gray-50 text-gray-600"
                }`}>
                  {detailTask.status}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-muted-foreground">Type</p>
                  <p className="font-medium capitalize">{detailTask.task_type}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Progress</p>
                  <p className="font-medium">{detailTask.progress_percent}%</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Step</p>
                  <p className="font-medium">{detailTask.current_step ?? 0} / {detailTask.total_steps ?? "?"}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Created</p>
                  <p className="font-medium">{new Date(detailTask.created_at).toLocaleString()}</p>
                </div>
                {(() => {
                  const meta = detailTask.result_json as Record<string, unknown> | undefined
                  return meta?.model_used ? (
                    <div className="col-span-2">
                      <p className="text-muted-foreground">Model Assigned</p>
                      <p className="font-medium">{String(meta.model_used)}</p>
                      <p className="text-xs text-muted-foreground">{String(meta.base_url ?? "")}</p>
                    </div>
                  ) : null
                })()}
                {detailTask.started_at && (
                  <div>
                    <p className="text-muted-foreground">Started</p>
                    <p className="font-medium">{new Date(detailTask.started_at).toLocaleString()}</p>
                  </div>
                )}
                {detailTask.completed_at && (
                  <div>
                    <p className="text-muted-foreground">Completed</p>
                    <p className="font-medium">{new Date(detailTask.completed_at).toLocaleString()}</p>
                  </div>
                )}
              </div>

              {detailTask.error_message && (
                <div className="bg-red-50 border border-red-200 rounded-md p-3">
                  <div className="flex items-center gap-2 text-red-600 font-medium mb-1">
                    <AlertTriangle className="h-4 w-4" />
                    Error
                  </div>
                  <pre className="text-xs text-red-700 whitespace-pre-wrap">{detailTask.error_message}</pre>
                </div>
              )}

              {/* Raw JSON Output */}
              <div>
                <div className="flex items-center justify-between mb-1">
                  <p className="font-medium">Raw JSON Output</p>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 text-xs"
                    onClick={() => copyJsonToClipboard(detailTask.result_json ?? {})}
                  >
                    {copiedJson ? <CheckCircle className="h-3 w-3 mr-1 text-green-500" /> : <FileJson className="h-3 w-3 mr-1" />}
                    {copiedJson ? "Copied" : "Copy JSON"}
                  </Button>
                </div>
                <pre className="bg-muted rounded-md p-3 text-xs overflow-auto max-h-64 border">
                  {JSON.stringify(detailTask.result_json ?? {}, null, 2)}
                </pre>
              </div>

              {detailTask.status === "running" && progressMap[detailTask.id] && (
                <div>
                  <p className="font-medium mb-1">Live Progress</p>
                  <Progress value={progressMap[detailTask.id].percent} className="h-2" />
                  <p className="text-xs text-muted-foreground mt-1">{progressMap[detailTask.id].message}</p>
                </div>
              )}
            </div>
          ) : (
            <p className="text-muted-foreground text-center py-8">Loading task details…</p>
          )}
        </DialogContent>
      </Dialog>

      <div className="space-y-3">
        {tasks.map((task: Task, index: number) => {
          const progress = progressMap[task.id]
          const isExpanded = expandedTasks.has(task.id)
          const isHighlighted = searchParams.get("highlight") === task.id

          return (
            <motion.div
              key={task.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
            >
              <AnimatedCard className={`p-0 overflow-hidden ${isHighlighted ? 'ring-2 ring-blue-400 ring-offset-2' : ''}`}>
                <div
                  className="p-4 cursor-pointer hover:bg-muted/30 transition-colors"
                  onClick={() => toggleExpanded(task.id)}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className={`h-3 w-3 rounded-full ${getStatusColor(task.status)} ${task.status === 'running' ? 'animate-pulse' : ''}`} />
                      <div>
                        <p className="font-medium capitalize">
                          {task.task_type}
                          <span className="ml-2 text-xs px-2 py-0.5 rounded-full bg-muted">
                            {task.status}
                          </span>
                        </p>
                        <p className="text-sm text-muted-foreground">
                          {task.status === "running" && progress
                            ? progress.message
                            : task.error_message || `Created ${new Date(task.created_at).toLocaleString()}`}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-7 text-xs"
                        onClick={(e) => {
                          e.stopPropagation()
                          handleOpenDetail(task.id)
                        }}
                      >
                        <Eye className="h-3 w-3 mr-1" />
                        View
                      </Button>
                      {task.status === "running" && (
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={(e) => {
                            e.stopPropagation()
                            cancelMutation.mutate(task.id)
                          }}
                        >
                          <Pause className="h-4 w-4" />
                        </Button>
                      )}
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={(e) => {
                          e.stopPropagation()
                          cancelMutation.mutate(task.id)
                        }}
                      >
                        <X className="h-4 w-4" />
                      </Button>
                      {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                    </div>
                  </div>

                  {(task.status === "running" || task.status === "completed") && (
                    <div className="mt-3">
                      <Progress
                        value={progress?.percent ?? task.progress_percent ?? (task.status === "completed" ? 100 : 0)}
                        className="h-2"
                      />
                      <div className="mt-1 flex justify-between text-xs text-muted-foreground">
                        <span>Step {task.current_step || 0} / {task.total_steps || "?"}</span>
                        <span>{progress?.percent ?? task.progress_percent ?? 0}%</span>
                      </div>
                    </div>
                  )}
                </div>

                <AnimatePresence>
                  {isExpanded && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: "auto", opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.2 }}
                      className="border-t bg-muted/30"
                    >
                      <div className="p-4 text-sm space-y-2">
                        <p>
                          <span className="font-medium">Task ID:</span>{" "}
                          <button
                            className="text-accent hover:underline"
                            onClick={() => handleOpenDetail(task.id)}
                          >
                            {task.id}
                          </button>
                        </p>
                        <p><span className="font-medium">Created:</span> {new Date(task.created_at).toLocaleString()}</p>
                        {task.started_at && <p><span className="font-medium">Started:</span> {new Date(task.started_at).toLocaleString()}</p>}
                        {task.completed_at && <p><span className="font-medium">Completed:</span> {new Date(task.completed_at).toLocaleString()}</p>}
                        {task.error_message && <p className="text-red-500"><span className="font-medium">Error:</span> {task.error_message}</p>}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </AnimatedCard>
            </motion.div>
          )
        })}

        {tasks.length === 0 && (
          <AnimatedCard className="p-8 text-center">
            <ListTodo className="mx-auto h-8 w-8 text-muted-foreground mb-2" />
            <p className="text-muted-foreground">No tasks in the queue</p>
          </AnimatedCard>
        )}
      </div>
    </div>
  )
}
