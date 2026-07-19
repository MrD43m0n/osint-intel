import { api } from "../utils/api"

export interface Task {
  id: string
  incident_id: string
  title: string
  description?: string
  priority: string
  status: string
  assigned_to?: string
  created_by?: string
  due_at?: string
  completed_at?: string
  created_at: string
}

export interface CreateTaskPayload {
  incident_id: string
  title: string
  description?: string
  priority: string
  assigned_to?: string
}

export const tasksService = {
  list: (params?: { incident_id?: string; status?: string; priority?: string }) => {
    const qs = new URLSearchParams()
    if (params?.incident_id) qs.set("incident_id", params.incident_id)
    if (params?.status) qs.set("status", params.status)
    if (params?.priority) qs.set("priority", params.priority)
    return api.get<Task[]>(`/c2/tasks${qs.toString() ? `?${qs}` : ""}`)
  },

  create: (data: CreateTaskPayload) => {
    const qs = new URLSearchParams({
      incident_id: data.incident_id,
      title: data.title,
      priority: data.priority,
    })
    if (data.description) qs.set("description", data.description)
    if (data.assigned_to) qs.set("assigned_to", data.assigned_to)
    return api.post<{ ok: boolean; id: string }>(`/c2/tasks?${qs}`)
  },

  update: (taskId: string, status?: string, assignedTo?: string) => {
    const qs = new URLSearchParams()
    if (status) qs.set("status", status)
    if (assignedTo) qs.set("assigned_to", assignedTo)
    return api.patch<{ ok: boolean; id: string }>(`/c2/tasks/${taskId}?${qs}`)
  },

  complete: (taskId: string) =>
    api.post<{ ok: boolean; id: string }>(`/c2/tasks/${taskId}/complete`),
}
