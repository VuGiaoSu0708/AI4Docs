import { useState } from "react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { Link, useNavigate } from "react-router-dom"
import { motion } from "framer-motion"
import { FolderOpen, FileText, ListTodo, HardDrive, Plus, TrendingUp, Trash2, AlertCircle } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { AnimatedCard } from "@/components/shared/AnimatedCard"
import { listProjects, listTasks, getStorageSummary, createProject, deleteProject } from "@/services/api"
import type { Project, Task } from "@/types"

export function Dashboard() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [showNewProject, setShowNewProject] = useState(false)
  const [newProjectName, setNewProjectName] = useState("")
  const [newProjectDescription, setNewProjectDescription] = useState("")

  const { data: projectsData, refetch: refetchProjects } = useQuery({
    queryKey: ["projects"],
    queryFn: () => listProjects(1, 20).then((r) => r.data),
  })

  const { data: tasksData } = useQuery({
    queryKey: ["tasks"],
    queryFn: () => listTasks({ page: 1, page_size: 5 }).then((r) => r.data),
  })

  const { data: storageData } = useQuery({
    queryKey: ["storage"],
    queryFn: () => getStorageSummary().then((r) => r.data),
  })

  const createProjectMutation = useMutation({
    mutationFn: createProject,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] })
      refetchProjects()
      setShowNewProject(false)
      setNewProjectName("")
      setNewProjectDescription("")
    },
  })

  const deleteProjectMutation = useMutation({
    mutationFn: deleteProject,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] })
      refetchProjects()
    },
  })

  const handleCreateProject = (e: React.FormEvent) => {
    e.preventDefault()
    if (!newProjectName.trim()) return
    createProjectMutation.mutate({
      name: newProjectName.trim(),
      description: newProjectDescription.trim() || undefined,
    })
  }

  const handleDeleteProject = (e: React.MouseEvent, projectId: string) => {
    e.preventDefault()
    e.stopPropagation()
    if (window.confirm("Are you sure you want to delete this project? All documents will be removed.")) {
      deleteProjectMutation.mutate(projectId)
    }
  }

  const projects = projectsData?.items || []
  const tasks = tasksData?.items || []
  const runningTasks = tasks.filter((t: Task) => t.status === "running")

  const stats = [
    { label: "Projects", value: projectsData?.total || 0, icon: FolderOpen, color: "text-blue-500", bg: "bg-blue-50" },
    { label: "Documents", value: projects.reduce((acc: number, p: Project) => acc + p.document_count, 0), icon: FileText, color: "text-green-500", bg: "bg-green-50" },
    { label: "Running Tasks", value: runningTasks.length, icon: ListTodo, color: "text-amber-500", bg: "bg-amber-50" },
    { label: "Storage Used", value: storageData?.total_human || "0 B", icon: HardDrive, color: "text-purple-500", bg: "bg-purple-50" },
  ]

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <motion.h1
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-3xl font-bold"
        >
          Dashboard
        </motion.h1>
        <Button onClick={() => setShowNewProject(true)}>
          <Plus className="mr-2 h-4 w-4" />
          New Project
        </Button>
      </div>

      {/* New Project Dialog */}
      <Dialog open={showNewProject} onOpenChange={setShowNewProject}>
        <DialogContent>
          <form onSubmit={handleCreateProject}>
            <DialogHeader>
              <DialogTitle>Create New Project</DialogTitle>
              <DialogDescription>
                Enter a name and optional description for your new project.
              </DialogDescription>
            </DialogHeader>
            <div className="grid gap-4 py-4">
              {createProjectMutation.isError && (
                <div className="flex items-center gap-2 text-sm text-red-600 bg-red-50 p-3 rounded-md">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>Failed to create project. Please try again.</span>
                </div>
              )}
              <div className="grid gap-2">
                <Label htmlFor="name">Name</Label>
                <Input
                  id="name"
                  value={newProjectName}
                  onChange={(e) => setNewProjectName(e.target.value)}
                  placeholder="Project name"
                  required
                />
              </div>
              <div className="grid gap-2">
                <Label htmlFor="description">Description</Label>
                <Textarea
                  id="description"
                  value={newProjectDescription}
                  onChange={(e) => setNewProjectDescription(e.target.value)}
                  placeholder="Optional description"
                />
              </div>
            </div>
            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setShowNewProject(false)
                  createProjectMutation.reset()
                }}
              >
                Cancel
              </Button>
              <Button type="submit" disabled={createProjectMutation.isPending || !newProjectName.trim()}>
                {createProjectMutation.isPending ? "Creating..." : "Create"}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat, index) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.1 }}
          >
            <AnimatedCard className="relative overflow-hidden">
              <div className={`absolute top-0 right-0 p-3 rounded-bl-xl ${stat.bg}`}>
                <stat.icon className={`h-5 w-5 ${stat.color}`} />
              </div>
              <p className="text-sm text-muted-foreground">{stat.label}</p>
              <p className="text-3xl font-bold mt-1">{stat.value}</p>
            </AnimatedCard>
          </motion.div>
        ))}
      </div>

      {/* Main Content Grid */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Recent Projects */}
        <AnimatedCard>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Projects</h2>
            <Button variant="ghost" size="sm" onClick={() => navigate("/projects")}>
              View All
            </Button>
          </div>
          <div className="space-y-3">
            {projects.map((project: Project, index: number) => (
              <motion.div
                key={project.id}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1 }}
              >
                <Link
                  to={`/projects/${project.id}`}
                  className="flex items-center justify-between p-3 rounded-lg border border-border/50 hover:bg-muted/50 transition-colors group"
                >
                  <div className="flex items-center gap-3 flex-1 min-w-0">
                    <div className="h-10 w-10 rounded-lg bg-blue-50 flex items-center justify-center shrink-0">
                      <FolderOpen className="h-5 w-5 text-blue-500" />
                    </div>
                    <div className="min-w-0">
                      <p className="font-medium group-hover:text-accent transition-colors truncate">{project.name}</p>
                      <p className="text-xs text-muted-foreground">
                        {project.document_count} documents • {(project.total_size_bytes / 1024 / 1024).toFixed(1)} MB
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <TrendingUp className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 opacity-0 group-hover:opacity-100 transition-opacity"
                      onClick={(e) => handleDeleteProject(e, project.id)}
                    >
                      <Trash2 className="h-4 w-4 text-muted-foreground hover:text-red-500" />
                    </Button>
                  </div>
                </Link>
              </motion.div>
            ))}
            {projects.length === 0 && (
              <p className="text-sm text-muted-foreground text-center py-8">No projects yet. Create one to get started.</p>
            )}
          </div>
        </AnimatedCard>

        {/* Recent Tasks */}
        <AnimatedCard>
          <h2 className="text-lg font-semibold mb-4">Recent Tasks</h2>
          <div className="space-y-3">
            {tasks.slice(0, 5).map((task: Task, index: number) => (
              <motion.div
                key={task.id}
                initial={{ opacity: 0, x: 10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1 }}
                className="flex items-center justify-between p-3 rounded-lg border border-border/50"
              >
                <div className="flex items-center gap-3">
                  <div className={`h-2 w-2 rounded-full ${
                    task.status === "completed" ? "bg-green-500" :
                    task.status === "running" ? "bg-blue-500 animate-pulse" :
                    task.status === "failed" ? "bg-red-500" :
                    "bg-gray-500"
                  }`} />
                  <div>
                    <p className="font-medium capitalize text-sm">{task.task_type}</p>
                    <p className="text-xs text-muted-foreground">
                      {task.status} • {task.progress_percent}%
                    </p>
                  </div>
                </div>
              </motion.div>
            ))}
            {tasks.length === 0 && (
              <p className="text-sm text-muted-foreground text-center py-8">No tasks yet.</p>
            )}
          </div>
        </AnimatedCard>
      </div>
    </div>
  )
}
