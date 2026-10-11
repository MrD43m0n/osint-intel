import { api } from "../utils/api"

export interface Task {
  id: string
  incident_id: string
  unit_id?: string
  title: string
  description?: string
  priority: string
  status: string
  assigned_to?: string
  created_by?: string
  due_at?: string
  completed_at?: string
  created_at: string
  updated_at?: string
  deleted_at?: string | null
}

export interface CreateTaskPayload {
  incident_id: string
  title: string
  description?: string
  priority?: string
  status?: string
  assigned_to?: string
  unit_id?: string
  due_at?: string
}

export const tasksService = {
  list: (params?: {
    incident_id?: string
    status?: string
    priority?: string
    include_deleted?: boolean
  }) => {
    const qs = new URLSearchParams()
    if (params?.incident_id) qs.set("incident_id", params.incident_id)
    if (params?.status) qs.set("status", params.status)
    if (params?.priority) qs.set("priority", params.priority)
    if (params?.include_deleted) qs.set("include_deleted", "true")
    return api.get<Task[]>(`/c2/tasks${qs.toString() ? `?${qs}` : ""}`)
  },

  create: (data: CreateTaskPayload) => api.post<Task>("/c2/tasks", data),

  update: (taskId: string, data: Partial<CreateTaskPayload> & { completed_at?: string }) =>
    api.patch<Task>(`/c2/tasks/${taskId}`, data),

  setStatus: (taskId: string, status: string) =>
    api.patch<Task>(`/c2/tasks/${taskId}`, { status }),

  complete: (taskId: string) => api.post<Task>(`/c2/tasks/${taskId}/complete`),

  remove: (taskId: string) => api.delete<void>(`/c2/tasks/${taskId}`),

  restore: (taskId: string) => api.post<Task>(`/c2/tasks/${taskId}/restore`),
}
