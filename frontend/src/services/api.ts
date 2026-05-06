import axios from 'axios'
import type { Project, Document, DocumentSection, Task, LLMConfig, PaginatedResponse, StorageSummary, Highlight, WorkerNode } from '@/types'

const api = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Projects
export const listProjects = (page = 1, page_size = 20) =>
  api.get<PaginatedResponse<Project>>('/projects', { params: { page, page_size } })

export const createProject = (data: { name: string; description?: string }) =>
  api.post<Project>('/projects', data)

export const getProject = (id: string) =>
  api.get<Project>(`/projects/${id}`)

export const updateProject = (id: string, data: { name?: string; description?: string }) =>
  api.put<Project>(`/projects/${id}`, data)

export const deleteProject = (id: string) =>
  api.delete(`/projects/${id}`)

// Documents
export const listDocuments = (params?: { project_id?: string; status?: string; page?: number; page_size?: number }) =>
  api.get<PaginatedResponse<Document>>('/documents', { params })

export const uploadDocument = (file: File, project_id: string, language?: string) => {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('project_id', project_id)
  if (language) formData.append('language', language)
  return api.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export const getDocument = (id: string) =>
  api.get<Document>(`/documents/${id}`)

export const deleteDocument = (id: string) =>
  api.delete(`/documents/${id}`)

// Sections
export const listSections = (document_id: string, language?: string, page = 1, page_size = 1000) =>
  api.get<PaginatedResponse<DocumentSection>>(`/sections/document/${document_id}`, { params: { language, page, page_size } })

export const translateSection = (section_id: string, target_language = 'vi', llm_config_id?: string) =>
  api.post(`/sections/${section_id}/translate`, { target_language, llm_config_id })

// Translation
export const translateDocument = (document_id: string, target_language = 'vi', llm_config_id?: string) =>
  api.post(`/translation/${document_id}`, { target_language, llm_config_id })

// Crawler
export const createCrawlJob = (data: {
  project_id: string
  url?: string
  title?: string
  use_js_hooks?: boolean
  hook_script?: string
  auto_translate?: boolean
  target_language?: string
}) => api.post('/crawler/jobs', data)

export const getCrawlJob = (id: string) =>
  api.get(`/crawler/jobs/${id}`)

// Agents
export const research = (data: { document_id: string; section_id?: string; selected_text: string; context?: string }) =>
  api.post('/agents/research', data)

export const summarize = (data: { document_id: string; section_id?: string; selected_text: string; context?: string }) =>
  api.post('/agents/summarize', data)

export const explainFormula = (data: { document_id: string; section_id?: string; selected_text: string; context?: string }) =>
  api.post('/agents/formula', data)

export const askAgent = (data: { document_id: string; section_id?: string; selected_text: string; question: string; context?: string }) =>
  api.post('/agents/ask', data)

export const semanticSearch = (data: { query: string; document_id?: string; limit?: number }) =>
  api.post('/agents/search/semantic', data)

export const keywordSearch = (data: { query: string; document_id?: string; limit?: number }) =>
  api.post('/agents/search/keyword', data)

// Tasks
export const listTasks = (params?: { project_id?: string; task_type?: string; status?: string; page?: number; page_size?: number }) =>
  api.get<PaginatedResponse<Task>>('/tasks', { params })

export const getTask = (id: string) =>
  api.get<Task>(`/tasks/${id}`)

export const cancelTask = (id: string) =>
  api.delete(`/tasks/${id}`)

export const subscribeTaskProgress = (taskId: string, onMessage: (data: unknown) => void) => {
  const eventSource = new EventSource(`/api/v1/tasks/${taskId}/progress`)
  eventSource.addEventListener('progress', (e: Event) => {
    onMessage(JSON.parse((e as MessageEvent).data))
  })
  eventSource.addEventListener('complete', (e: Event) => {
    onMessage(JSON.parse((e as MessageEvent).data))
    eventSource.close()
  })
  eventSource.addEventListener('error', (e: Event) => {
    const data = (e as MessageEvent).data || JSON.stringify({ error: 'SSE connection error' })
    onMessage(JSON.parse(data))
    eventSource.close()
  })
  return () => eventSource.close()
}

// Storage
export const getStorageSummary = () =>
  api.get<StorageSummary>('/storage/summary')

export const cleanupStorage = (data: { delete_temp_older_than_days?: number; delete_failed_tasks_older_than_days?: number; delete_orphans?: boolean }) =>
  api.post('/storage/cleanup', data)

// LLM Configs
export const listLLMConfigs = () =>
  api.get<LLMConfig[]>('/llm-configs')

export const createLLMConfig = (data: Omit<LLMConfig, 'id' | 'created_at' | 'updated_at'>) =>
  api.post<LLMConfig>('/llm-configs', data)

export const updateLLMConfig = (id: string, data: Partial<Omit<LLMConfig, 'id' | 'created_at' | 'updated_at'>>) =>
  api.put<LLMConfig>(`/llm-configs/${id}`, data)

export const deleteLLMConfig = (id: string) =>
  api.delete(`/llm-configs/${id}`)

export const testLLMConfig = (id: string) =>
  api.post(`/llm-configs/${id}/test`)

// Export
export const exportDocument = (document_id: string, format: string, mode: string) =>
  api.post(`/export/${document_id}`, { format, mode })

export const downloadExport = (task_id: string) =>
  api.get(`/export/${task_id}/download`, { responseType: 'blob' })

// Highlights
export const listHighlights = (document_id: string) =>
  api.get<Highlight[]>(`/agents/highlights/${document_id}`)

export const deleteHighlight = (id: string) =>
  api.delete(`/agents/highlights/${id}`)

// Workers
export const listWorkers = () =>
  api.get<WorkerNode[]>('/workers')

export const toggleWorker = (worker_id: string) =>
  api.patch<WorkerNode>(`/workers/${worker_id}/toggle`)

export const updateWorker = (worker_id: string, data: Partial<Pick<WorkerNode, 'is_active' | 'concurrency'>>) =>
  api.put<WorkerNode>(`/workers/${worker_id}`, data)

export default api
