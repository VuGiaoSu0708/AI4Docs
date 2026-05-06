import { useState, useEffect } from "react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { motion } from "framer-motion"
import { Settings, Plus, Trash2, TestTube, CheckCircle, XCircle, Server, Cpu, ToggleLeft, ToggleRight, Users } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { AnimatedCard } from "@/components/shared/AnimatedCard"
import {
  listLLMConfigs,
  createLLMConfig,
  updateLLMConfig,
  deleteLLMConfig,
  testLLMConfig,
  listWorkers,
  toggleWorker,
  updateWorker,
} from "@/services/api"
import type { LLMConfig, WorkerNode } from "@/types"

interface OllamaModel {
  name: string
  model: string
  size?: number
  parameter_size?: string
  quantization_level?: string
  family?: string
}

async function fetchOllamaModels(): Promise<OllamaModel[]> {
  const res = await fetch("/api/v1/llm-configs/ollama-models")
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Failed to fetch Ollama models" }))
    throw new Error(err.detail)
  }
  const data = await res.json()
  return data.models || []
}

export function SettingsPage() {
  const queryClient = useQueryClient()
  const [editingId, setEditingId] = useState<string | null>(null)
  const [formData, setFormData] = useState<Partial<LLMConfig>>({
    name: "",
    provider_type: "openai",
    base_url: "",
    api_key: "",
    model_name: "",
    rank: "medium",
    is_active: true,
    is_default: false,
  })

  const { data: configsData } = useQuery({
    queryKey: ["llm-configs"],
    queryFn: () => listLLMConfigs().then((r) => r.data),
  })

  const { data: workersData, refetch: refetchWorkers } = useQuery({
    queryKey: ["workers"],
    queryFn: () => listWorkers().then((r) => r.data),
  })

  const toggleWorkerMutation = useMutation({
    mutationFn: toggleWorker,
    onSuccess: () => refetchWorkers(),
  })

  const updateWorkerMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Pick<WorkerNode, 'is_active' | 'concurrency'>> }) =>
      updateWorker(id, data),
    onSuccess: () => refetchWorkers(),
  })

  const {
    data: ollamaModels,
    error: ollamaError,
    isLoading: ollamaLoading,
  } = useQuery({
    queryKey: ["ollama-models"],
    queryFn: fetchOllamaModels,
    retry: 1,
  })

  const createMutation = useMutation({
    mutationFn: createLLMConfig,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["llm-configs"] })
      resetForm()
    },
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<LLMConfig> }) =>
      updateLLMConfig(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["llm-configs"] })
      setEditingId(null)
      resetForm()
    },
  })

  const deleteMutation = useMutation({
    mutationFn: deleteLLMConfig,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["llm-configs"] }),
  })

  const resetForm = () => {
    setFormData({
      name: "",
      provider_type: "openai",
      base_url: "",
      api_key: "",
      model_name: "",
      rank: "medium",
      is_active: true,
      is_default: false,
    })
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (editingId) {
      updateMutation.mutate({ id: editingId, data: formData })
    } else {
      createMutation.mutate(formData as Omit<LLMConfig, "id" | "created_at" | "updated_at">)
    }
  }

  const handleEdit = (config: LLMConfig) => {
    setEditingId(config.id)
    setFormData(config)
  }

  const [modelRanks, setModelRanks] = useState<Record<string, string>>({})

  const getModelRank = (modelName: string) => modelRanks[modelName] || "medium"
  const setModelRank = (modelName: string, rank: string) =>
    setModelRanks((prev) => ({ ...prev, [modelName]: rank }))

  const handleAddOllamaModel = (model: OllamaModel) => {
    const rank = getModelRank(model.model)
    const baseUrl = window.location.hostname === "localhost"
      ? "http://host.docker.internal:11434/v1"
      : "http://localhost:11434/v1"

    createMutation.mutate({
      name: model.name || model.model,
      provider_type: "ollama",
      base_url: baseUrl,
      api_key: "",
      model_name: model.model,
      rank: rank as "high" | "medium" | "low",
      is_active: true,
      is_default: false,
    })
  }

  const configs = configsData || []

  const rankColors: Record<string, string> = {
    high: "bg-amber-50 text-amber-600 border-amber-200",
    medium: "bg-blue-50 text-blue-600 border-blue-200",
    low: "bg-green-50 text-green-600 border-green-200",
  }

  return (
    <div className="space-y-6">
      <motion.h1
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-3xl font-bold flex items-center gap-2"
      >
        <Settings className="h-6 w-6" />
        Settings
      </motion.h1>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Add/Edit Form */}
        <AnimatedCard>
          <h2 className="text-lg font-semibold mb-4">{editingId ? "Edit" : "Add"} LLM Configuration</h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label>Name</Label>
              <Input
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                placeholder="Gemma 4 31B"
              />
            </div>
            <div>
              <Label>Provider</Label>
              <select
                value={formData.provider_type}
                onChange={(e) => setFormData({ ...formData, provider_type: e.target.value })}
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              >
                <option value="openai">OpenAI Compatible</option>
                <option value="ollama">Ollama</option>
                <option value="custom">Custom</option>
              </select>
            </div>
            <div>
              <Label>Base URL</Label>
              <Input
                value={formData.base_url}
                onChange={(e) => setFormData({ ...formData, base_url: e.target.value })}
                placeholder="http://localhost:8080/v1"
              />
            </div>
            <div>
              <Label>API Key (optional)</Label>
              <Input
                type="password"
                value={formData.api_key || ""}
                onChange={(e) => setFormData({ ...formData, api_key: e.target.value })}
              />
            </div>
            <div>
              <Label>Model Name</Label>
              <Input
                value={formData.model_name}
                onChange={(e) => setFormData({ ...formData, model_name: e.target.value })}
                placeholder="gemma4:31b-cloud"
              />
            </div>
            <div>
              <Label>Rank</Label>
              <select
                value={formData.rank}
                onChange={(e) => setFormData({ ...formData, rank: e.target.value })}
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              >
                <option value="high">High (Complex tasks)</option>
                <option value="medium">Medium (Summarization)</option>
                <option value="low">Low (Simple tasks)</option>
              </select>
            </div>
            <div className="flex items-center gap-4">
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={formData.is_active}
                  onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                  className="rounded border-gray-300"
                />
                Active
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={formData.is_default}
                  onChange={(e) => setFormData({ ...formData, is_default: e.target.checked })}
                  className="rounded border-gray-300"
                />
                Default
              </label>
            </div>
            <div className="flex gap-2">
              <Button type="submit" disabled={createMutation.isPending || updateMutation.isPending}>
                <Plus className="mr-2 h-4 w-4" />
                {editingId ? "Update" : "Add"}
              </Button>
              {editingId && (
                <Button type="button" variant="outline" onClick={() => { setEditingId(null); resetForm(); }}>
                  Cancel
                </Button>
              )}
            </div>
          </form>
        </AnimatedCard>

        <div className="space-y-6">
          {/* Detected Ollama Models */}
          <AnimatedCard>
            <div className="flex items-center gap-2 mb-4">
              <Server className="h-5 w-5 text-muted-foreground" />
              <h2 className="text-lg font-semibold">Detected Ollama Models</h2>
            </div>
            {ollamaLoading && (
              <p className="text-sm text-muted-foreground">Scanning Ollama host…</p>
            )}
            {ollamaError && (
              <div className="text-sm text-amber-600 bg-amber-50 p-3 rounded-md">
                <p className="font-medium">Ollama not reachable</p>
                <p className="mt-1">Make sure Ollama is running with <code className="bg-white px-1 rounded">OLLAMA_HOST=0.0.0.0</code>.</p>
              </div>
            )}
            {ollamaModels && ollamaModels.length === 0 && (
              <p className="text-sm text-muted-foreground">No models found on the Ollama host.</p>
            )}
            {ollamaModels && ollamaModels.length > 0 && (
              <div className="space-y-3">
                {ollamaModels.map((model) => {
                  const exists = configs.some((c: LLMConfig) => c.model_name === model.model)
                  return (
                    <div
                      key={model.model}
                      className="flex items-center justify-between p-3 rounded-lg border border-border/50 bg-muted/20"
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <Cpu className="h-4 w-4 text-muted-foreground shrink-0" />
                        <div className="min-w-0">
                          <p className="font-medium text-sm truncate">{model.name || model.model}</p>
                          <p className="text-xs text-muted-foreground">
                            {model.parameter_size} {model.quantization_level && `• ${model.quantization_level}`}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        {exists ? (
                          <span className="text-xs px-2 py-1 rounded-full bg-green-50 text-green-600 border border-green-200">
                            Added
                          </span>
                        ) : (
                          <>
                            <select
                              value={getModelRank(model.model)}
                              onChange={(e) => setModelRank(model.model, e.target.value)}
                              className="text-xs rounded-md border border-input bg-background px-2 py-1"
                            >
                              <option value="high">High</option>
                              <option value="medium">Medium</option>
                              <option value="low">Low</option>
                            </select>
                            <Button
                              size="sm"
                              className="h-7 text-xs"
                              onClick={() => handleAddOllamaModel(model)}
                              disabled={createMutation.isPending}
                            >
                              Add
                            </Button>
                          </>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </AnimatedCard>

          {/* Worker Nodes */}
          <AnimatedCard>
            <div className="flex items-center gap-2 mb-4">
              <Users className="h-5 w-5 text-muted-foreground" />
              <h2 className="text-lg font-semibold">Worker Nodes</h2>
            </div>
            {workersData && workersData.length === 0 && (
              <p className="text-sm text-muted-foreground">No workers registered.</p>
            )}
            {workersData && workersData.length > 0 && (
              <div className="space-y-3">
                {workersData.map((worker: WorkerNode) => (
                  <div
                    key={worker.id}
                    className="flex items-center justify-between p-3 rounded-lg border border-border/50 bg-muted/20"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="font-medium text-sm">{worker.name}</p>
                        {worker.is_active ? (
                          <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-green-50 text-green-600 border border-green-200">
                            Active
                          </span>
                        ) : (
                          <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-gray-100 text-gray-500 border border-gray-200">
                            Inactive
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {worker.queue_name} • concurrency {worker.concurrency}
                      </p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <label className="flex items-center gap-1.5 text-xs text-muted-foreground">
                        Concurrency
                        <input
                          type="number"
                          min={1}
                          max={16}
                          value={worker.concurrency}
                          onChange={(e) =>
                            updateWorkerMutation.mutate({
                              id: worker.id,
                              data: { concurrency: parseInt(e.target.value, 10) || 1 },
                            })
                          }
                          className="w-12 h-6 text-xs rounded border border-input bg-background px-1 py-0.5"
                        />
                      </label>
                      <button
                        onClick={() => toggleWorkerMutation.mutate(worker.id)}
                        className="p-1 rounded hover:bg-muted transition-colors"
                        title={worker.is_active ? 'Deactivate worker' : 'Activate worker'}
                      >
                        {worker.is_active ? (
                          <ToggleRight className="h-5 w-5 text-green-600" />
                        ) : (
                          <ToggleLeft className="h-5 w-5 text-gray-400" />
                        )}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </AnimatedCard>

          {/* Config List */}
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Saved Configurations</h2>
            {configs.map((config: LLMConfig, index: number) => (
              <motion.div
                key={config.id}
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1 }}
              >
                <AnimatedCard className="group">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <h3 className="font-semibold">{config.name}</h3>
                        <span className={`text-xs px-2 py-0.5 rounded-full border ${rankColors[config.rank]}`}>
                          {config.rank}
                        </span>
                        {config.is_default && (
                          <span className="text-xs px-2 py-0.5 rounded-full bg-accent text-white">
                            Default
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-muted-foreground">
                        {config.model_name} @ {config.base_url}
                      </p>
                      <div className="flex items-center gap-2 mt-2">
                        {config.is_active ? (
                          <span className="flex items-center gap-1 text-xs text-green-600">
                            <CheckCircle className="h-3 w-3" /> Online
                          </span>
                        ) : (
                          <span className="flex items-center gap-1 text-xs text-red-600">
                            <XCircle className="h-3 w-3" /> Offline
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="flex items-center gap-1">
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8"
                        onClick={() => testLLMConfig(config.id)}
                      >
                        <TestTube className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleEdit(config)}
                      >
                        Edit
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 opacity-0 group-hover:opacity-100 transition-opacity"
                        onClick={() => deleteMutation.mutate(config.id)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </AnimatedCard>
              </motion.div>
            ))}
            {configs.length === 0 && (
              <AnimatedCard className="p-8 text-center">
                <Settings className="mx-auto h-8 w-8 text-muted-foreground mb-2" />
                <p className="text-muted-foreground">No LLM configs yet.</p>
              </AnimatedCard>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
