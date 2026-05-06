import { useState } from "react"
import { useParams, Link, useNavigate } from "react-router-dom"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { motion } from "framer-motion"
import { FolderOpen, Upload, Trash2, FileText, ArrowLeft, LayoutGrid, List, FileUp } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Progress } from "@/components/ui/progress"
import { AnimatedCard } from "@/components/shared/AnimatedCard"
import {
  listDocuments,
  uploadDocument,
  deleteDocument,
  listProjects,
  deleteProject,
} from "@/services/api"
import type { Document, Project } from "@/types"

export function ProjectView() {
  const { projectId } = useParams<{ projectId?: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid')
  const [uploadProgress] = useState<Record<string, number>>({})

  const { data: projectsData, refetch: refetchProjects } = useQuery({
    queryKey: ["projects"],
    queryFn: () => listProjects().then((r) => r.data),
  })

  const { data: docsData, refetch } = useQuery({
    queryKey: ["documents", projectId],
    queryFn: () =>
      listDocuments({ project_id: projectId, page: 1, page_size: 50 }).then(
        (r) => r.data
      ),
    enabled: !!projectId,
  })

  const uploadMutation = useMutation({
    mutationFn: ({ file, project_id }: { file: File; project_id: string }) =>
      uploadDocument(file, project_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents", projectId] })
      refetch()
    },
  })

  const deleteDocMutation = useMutation({
    mutationFn: deleteDocument,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents", projectId] })
      refetch()
    },
  })

  const deleteProjectMutation = useMutation({
    mutationFn: deleteProject,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] })
      refetchProjects()
      navigate("/projects")
    },
  })

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file && projectId) {
      uploadMutation.mutate({ file, project_id: projectId })
    }
  }

  const handleDeleteProject = () => {
    if (!projectId) return
    if (window.confirm("Are you sure you want to delete this project? All documents will be removed.")) {
      deleteProjectMutation.mutate(projectId)
    }
  }

  const currentProject = projectsData?.items.find(
    (p: Project) => p.id === projectId
  )

  const documents = docsData?.items || []

  if (!projectId) {
    return (
      <div className="space-y-6">
        <motion.h1
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-3xl font-bold"
        >
          Projects
        </motion.h1>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {projectsData?.items.map((project: Project, index: number) => (
            <motion.div
              key={project.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
            >
              <AnimatedCard className="hover:shadow-md transition-shadow h-full group">
                <div className="flex items-start gap-4">
                  <Link to={`/projects/${project.id}`} className="flex items-start gap-4 flex-1 min-w-0">
                    <div className="h-12 w-12 rounded-xl bg-blue-50 flex items-center justify-center shrink-0">
                      <FolderOpen className="h-6 w-6 text-blue-500" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <h3 className="font-semibold text-lg truncate">{project.name}</h3>
                      <p className="text-sm text-muted-foreground mt-1">
                        {project.document_count} documents
                      </p>
                      <p className="text-sm text-muted-foreground">
                        {(project.total_size_bytes / 1024 / 1024).toFixed(1)} MB
                      </p>
                    </div>
                  </Link>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8 opacity-0 group-hover:opacity-100 transition-opacity shrink-0"
                    onClick={(e) => {
                      e.preventDefault()
                      e.stopPropagation()
                      if (window.confirm(`Delete "${project.name}"? All documents will be removed.`)) {
                        deleteProjectMutation.mutate(project.id)
                      }
                    }}
                  >
                    <Trash2 className="h-4 w-4 text-muted-foreground hover:text-red-500" />
                  </Button>
                </div>
              </AnimatedCard>
            </motion.div>
          ))}
        </div>
        {projectsData?.items.length === 0 && (
          <AnimatedCard className="p-12 text-center">
            <FolderOpen className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
            <p className="text-muted-foreground">No projects yet.</p>
            <p className="text-sm text-muted-foreground mt-1">Create a project from the Dashboard to get started.</p>
          </AnimatedCard>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/projects">
          <Button variant="ghost" size="icon" className="h-8 w-8">
            <ArrowLeft className="h-4 w-4" />
          </Button>
        </Link>
        <div className="flex-1 min-w-0">
          <motion.h1
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-3xl font-bold truncate"
          >
            {currentProject?.name || "Project"}
          </motion.h1>
          <p className="text-sm text-muted-foreground">
            {documents.length} documents • {currentProject ? (currentProject.total_size_bytes / 1024 / 1024).toFixed(1) : 0} MB
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          className="text-red-600 hover:text-red-700 hover:bg-red-50"
          onClick={handleDeleteProject}
          disabled={deleteProjectMutation.isPending}
        >
          <Trash2 className="h-4 w-4 mr-2" />
          Delete Project
        </Button>
      </div>

      {/* Upload Area */}
      <AnimatedCard>
        <div className="flex items-center gap-4">
          <div className="flex-1">
            <label className="flex items-center gap-2 px-4 py-2 border-2 border-dashed border-border rounded-lg hover:border-accent hover:bg-accent/5 transition-colors cursor-pointer">
              <FileUp className="h-5 w-5 text-muted-foreground" />
              <span className="text-sm text-muted-foreground">Click to upload or drag files here</span>
              <Input
                type="file"
                accept=".pdf,.docx,.txt,.md"
                onChange={handleFileUpload}
                className="hidden"
              />
            </label>
          </div>
          <div className="flex items-center gap-1 bg-muted rounded-lg p-1">
            <Button
              variant={viewMode === 'grid' ? 'secondary' : 'ghost'}
              size="icon"
              onClick={() => setViewMode('grid')}
              className="h-8 w-8"
            >
              <LayoutGrid className="h-4 w-4" />
            </Button>
            <Button
              variant={viewMode === 'list' ? 'secondary' : 'ghost'}
              size="icon"
              onClick={() => setViewMode('list')}
              className="h-8 w-8"
            >
              <List className="h-4 w-4" />
            </Button>
          </div>
        </div>
        {uploadMutation.isPending && (
          <Progress value={uploadProgress[uploadMutation.variables?.file.name || ""] || 0} className="mt-4" />
        )}
      </AnimatedCard>

      {/* Documents */}
      {viewMode === 'grid' ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {documents.map((doc: Document, index: number) => (
            <motion.div
              key={doc.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
            >
              <AnimatedCard className="group">
                <div className="flex items-start gap-4">
                  <div className="h-12 w-12 rounded-xl bg-muted flex items-center justify-center shrink-0">
                    <FileText className="h-6 w-6 text-muted-foreground" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <Link to={`/documents/${doc.id}`}>
                      <h3 className="font-medium truncate group-hover:text-accent transition-colors">{doc.filename}</h3>
                    </Link>
                    <p className="text-xs text-muted-foreground mt-1">
                      {doc.file_type} • {(doc.file_size / 1024 / 1024).toFixed(2)} MB
                    </p>
                    <div className="flex items-center gap-2 mt-2">
                      <span className={`text-xs px-2 py-0.5 rounded-full ${
                        doc.status === 'translated' ? 'bg-green-50 text-green-600' :
                        doc.status === 'processing' ? 'bg-amber-50 text-amber-600' :
                        'bg-gray-50 text-gray-600'
                      }`}>
                        {doc.status}
                      </span>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8 opacity-0 group-hover:opacity-100 transition-opacity"
                    onClick={() => deleteDocMutation.mutate(doc.id)}
                  >
                    <Trash2 className="h-4 w-4 text-muted-foreground" />
                  </Button>
                </div>
              </AnimatedCard>
            </motion.div>
          ))}
        </div>
      ) : (
        <AnimatedCard className="p-0">
          <div className="divide-y">
            {documents.map((doc: Document) => (
              <div key={doc.id} className="flex items-center justify-between p-4 hover:bg-muted/30 transition-colors group">
                <div className="flex items-center gap-4">
                  <FileText className="h-5 w-5 text-muted-foreground" />
                  <div>
                    <Link to={`/documents/${doc.id}`}>
                      <p className="font-medium group-hover:text-accent transition-colors">{doc.filename}</p>
                    </Link>
                    <p className="text-xs text-muted-foreground">
                      {doc.file_type} • {(doc.file_size / 1024 / 1024).toFixed(2)} MB • {doc.status}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Button variant="ghost" size="sm" asChild>
                    <Link to={`/documents/${doc.id}`}>Open</Link>
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => deleteDocMutation.mutate(doc.id)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </AnimatedCard>
      )}

      {documents.length === 0 && (
        <AnimatedCard className="p-12 text-center">
          <FileText className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
          <p className="text-muted-foreground">No documents in this project.</p>
          <p className="text-sm text-muted-foreground mt-1">Upload a file to get started.</p>
        </AnimatedCard>
      )}
    </div>
  )
}
