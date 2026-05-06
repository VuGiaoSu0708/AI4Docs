import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { motion } from "framer-motion"
import { HardDrive, Trash2, AlertTriangle } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"
import { AnimatedCard } from "@/components/shared/AnimatedCard"
import { getStorageSummary, cleanupStorage } from "@/services/api"

export function StorageAuditPage() {
  const queryClient = useQueryClient()

  const { data: storageData, refetch } = useQuery({
    queryKey: ["storage"],
    queryFn: () => getStorageSummary().then((r) => r.data),
  })

  const cleanupMutation = useMutation({
    mutationFn: cleanupStorage,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["storage"] })
      refetch()
    },
  })

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return "0 B"
    const k = 1024
    const sizes = ["B", "KB", "MB", "GB"]
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return `${(bytes / Math.pow(k, i)).toFixed(2)} ${sizes[i]}`
  }

  const storage = storageData
  const totalBytes = storage?.total_bytes || 0
  const maxBytes = 10 * 1024 * 1024 * 1024 // 10 GB
  const usagePercent = Math.min((totalBytes / maxBytes) * 100, 100)

  const breakdown = [
    { label: "Documents", bytes: storage?.by_type?.document || 0, color: "bg-blue-500" },
    { label: "Crawls", bytes: storage?.by_type?.crawl || 0, color: "bg-green-500" },
    { label: "Exports", bytes: storage?.by_type?.export || 0, color: "bg-purple-500" },
    { label: "Temp", bytes: storage?.by_type?.temp || 0, color: "bg-amber-500" },
    { label: "Orphaned", bytes: storage?.orphaned_bytes || 0, color: "bg-red-500" },
  ]

  return (
    <div className="space-y-6">
      <motion.h1
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-3xl font-bold flex items-center gap-2"
      >
        <HardDrive className="h-6 w-6" />
        Storage Audit
      </motion.h1>

      {/* Storage Overview */}
      <AnimatedCard>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Storage Usage</h2>
          <Button
            variant="outline"
            size="sm"
            onClick={() => cleanupMutation.mutate({})}
            disabled={cleanupMutation.isPending}
          >
            <Trash2 className="mr-2 h-4 w-4" />
            Cleanup
          </Button>
        </div>

        <div className="flex items-center gap-8 mb-6">
          <div className="relative h-32 w-32">
            <svg className="h-full w-full -rotate-90" viewBox="0 0 36 36">
              <path
                className="text-muted"
                d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                fill="none"
                stroke="currentColor"
                strokeWidth="3"
              />
              <path
                className="text-accent"
                d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                fill="none"
                stroke="currentColor"
                strokeWidth="3"
                strokeDasharray={`${usagePercent}, 100`}
              />
            </svg>
            <div className="absolute inset-0 flex items-center justify-center">
              <span className="text-2xl font-bold">{usagePercent.toFixed(0)}%</span>
            </div>
          </div>
          <div>
            <p className="text-3xl font-bold">{storage?.total_human || "0 B"}</p>
            <p className="text-sm text-muted-foreground">of {formatBytes(maxBytes)} used</p>
          </div>
        </div>

        <Progress value={usagePercent} className="h-3" />
      </AnimatedCard>

      {/* Breakdown */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {breakdown.map((item, index) => (
          <motion.div
            key={item.label}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.1 }}
          >
            <AnimatedCard>
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">{item.label}</span>
                <span className="font-semibold">{formatBytes(item.bytes)}</span>
              </div>
              <div className="mt-2 h-2 rounded-full bg-muted overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${totalBytes > 0 ? (item.bytes / totalBytes) * 100 : 0}%` }}
                  transition={{ duration: 0.5, delay: index * 0.1 }}
                  className={`h-full ${item.color}`}
                />
              </div>
            </AnimatedCard>
          </motion.div>
        ))}
      </div>

      {/* Per-Project Usage */}
      <AnimatedCard>
        <h2 className="text-lg font-semibold mb-4">Per-Project Usage</h2>
        <div className="space-y-3">
          {storage?.by_project?.map((project: Record<string, unknown>, index: number) => (
            <motion.div
              key={project.project_id as string}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: index * 0.1 }}
              className="flex items-center justify-between p-3 rounded-lg border border-border/50"
            >
              <span className="font-medium">{project.project_name as string}</span>
              <div className="flex items-center gap-4">
                <div className="w-32 h-2 rounded-full bg-muted overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${totalBytes > 0 ? ((project.size_bytes as number) / totalBytes) * 100 : 0}%` }}
                    transition={{ duration: 0.5 }}
                    className="h-full bg-accent"
                  />
                </div>
                <span className="font-medium w-20 text-right">{formatBytes(project.size_bytes as number)}</span>
              </div>
            </motion.div>
          ))}
          {(!storage?.by_project || storage.by_project.length === 0) && (
            <p className="text-center text-muted-foreground py-8">No project data</p>
          )}
        </div>
      </AnimatedCard>

      {/* Orphaned Files Warning */}
      {(storage?.orphaned_bytes || 0) > 0 && (
        <AnimatedCard className="border-red-200 bg-red-50">
          <div className="flex items-start gap-4">
            <AlertTriangle className="h-5 w-5 text-red-500 shrink-0 mt-0.5" />
            <div>
              <h3 className="font-semibold text-red-800">Orphaned Files Detected</h3>
              <p className="text-sm text-red-600 mt-1">
                {formatBytes(storage!.orphaned_bytes)} of files are not linked to any project or document.
              </p>
              <Button
                variant="outline"
                size="sm"
                className="mt-3 border-red-300 text-red-700 hover:bg-red-100"
                onClick={() => cleanupMutation.mutate({ delete_orphans: true })}
              >
                <Trash2 className="mr-2 h-4 w-4" />
                Clean Up Orphans
              </Button>
            </div>
          </div>
        </AnimatedCard>
      )}
    </div>
  )
}
