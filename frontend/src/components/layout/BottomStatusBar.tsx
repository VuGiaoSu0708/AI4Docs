import { motion } from "framer-motion"
import { ListTodo, HardDrive } from "lucide-react"
import { useQuery } from "@tanstack/react-query"
import { listTasks, getStorageSummary } from "@/services/api"

export function BottomStatusBar() {
  const { data: tasksData } = useQuery({
    queryKey: ["tasks-running"],
    queryFn: () => listTasks({ status: "running", page_size: 5 }).then((r) => r.data),
    refetchInterval: 5000,
  })

  const { data: storageData } = useQuery({
    queryKey: ["storage-summary"],
    queryFn: () => getStorageSummary().then((r) => r.data),
    refetchInterval: 30000,
  })

  const runningTasks = tasksData?.items || []

  return (
    <motion.div
      initial={{ y: 32 }}
      animate={{ y: 0 }}
      transition={{ delay: 0.5, duration: 0.3 }}
      className="h-8 border-t bg-card/90 backdrop-blur-sm flex items-center justify-between px-6 text-xs text-muted-foreground"
    >
      <div className="flex items-center gap-4">
        {runningTasks.length > 0 && (
          <div className="flex items-center gap-2">
            <ListTodo className="h-3 w-3 text-accent animate-pulse" />
            <span>{runningTasks.length} task{runningTasks.length > 1 ? 's' : ''} running</span>
            {runningTasks.map((task: { id: string; task_type: string; progress_percent: number }) => (
              <span key={task.id} className="text-accent">
                {task.task_type} ({task.progress_percent}%)
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="flex items-center gap-4">
        {storageData && (
          <div className="flex items-center gap-2">
            <HardDrive className="h-3 w-3" />
            <span>{storageData.total_human} used</span>
          </div>
        )}
      </div>
    </motion.div>
  )
}
