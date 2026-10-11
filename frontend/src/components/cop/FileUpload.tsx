import { Upload, FileText, Loader2, Trash2 } from "lucide-react"
import { useRef, useState, useEffect } from "react"
import { filesService, type FileOut } from "../../services/files.service"
import { useCanMutate } from "../../utils/roles"

interface FileUploadProps {
  incidentId: string
}

export function FileUpload({ incidentId }: FileUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [files, setFiles] = useState<FileOut[]>([])
  const [uploading, setUploading] = useState(false)
  const [loading, setLoading] = useState(true)
  const canMutate = useCanMutate()

  useEffect(() => {
    if (incidentId) {
      setLoading(true)
      filesService.list(incidentId)
        .then((res) => setFiles(res.files))
        .catch(() => {})
        .finally(() => setLoading(false))
    }
  }, [incidentId])

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      const uploaded = await filesService.upload(file, incidentId)
      setFiles((prev) => [...prev, uploaded])
    } catch (err) {
      console.error("Upload failed:", err)
    } finally {
      setUploading(false)
      if (inputRef.current) inputRef.current.value = ""
    }
  }

  const handleDelete = async (id: string) => {
    try {
      await filesService.delete(id)
      setFiles((prev) => prev.filter((f) => f.id !== id))
    } catch (err) {
      console.error("Delete failed:", err)
    }
  }

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <h4 className="text-[10px] font-semibold text-text-primary uppercase tracking-wider">Archivos adjuntos</h4>
        <button
          onClick={() => inputRef.current?.click()}
          disabled={uploading || !canMutate}
          title={canMutate ? undefined : "Se requiere rol analyst o superior"}
          className="flex items-center gap-1 text-[10px] text-blue-400 hover:text-blue-300 transition-colors disabled:opacity-50"
          aria-label="Subir archivo"
        >
          {uploading ? <Loader2 className="w-3 h-3 animate-spin" /> : <Upload className="w-3 h-3" />}
          Subir
        </button>
      </div>
      <input ref={inputRef} type="file" onChange={handleUpload} className="hidden" accept="image/*,.pdf,.doc,.docx,.txt,.csv" aria-label="Seleccionar archivo" />

      {loading ? (
        <div className="flex items-center justify-center py-3">
          <Loader2 className="w-4 h-4 animate-spin text-text-secondary" />
        </div>
      ) : files.length === 0 ? (
        <p className="text-[10px] text-text-secondary text-center py-2">Sin archivos adjuntos</p>
      ) : (
        <div className="space-y-1 max-h-40 overflow-y-auto">
          {files.map((file) => (
            <div key={file.id} className="flex items-center gap-2 text-[10px] text-text-secondary bg-bg-primary rounded-md p-1.5 group">
              {file.mime_type.startsWith("image/") ? (
                <button
                  onClick={() => filesService.open(file.id)}
                  className="shrink-0 cursor-pointer"
                  aria-label={`Abrir ${file.original_filename}`}
                >
                  <img
                    src={file.thumbnail_url || `/api/files/${file.id}/download?variant=thumb`}
                    alt={file.original_filename}
                    className="w-8 h-8 rounded object-cover"
                  />
                </button>
              ) : (
                <FileText className="w-4 h-4 shrink-0 text-text-secondary" />
              )}
              <div className="flex-1 min-w-0">
                <button
                  onClick={() => filesService.open(file.id)}
                  className="truncate block text-text-primary hover:text-blue-400 transition-colors cursor-pointer text-left w-full"
                >
                  {file.original_filename}
                </button>
                <span className="text-[8px]">{formatSize(file.size_bytes)}</span>
              </div>
              {canMutate && (
                <button
                  onClick={() => handleDelete(file.id)}
                  className="opacity-0 group-hover:opacity-100 transition-opacity text-red-400 hover:text-red-300"
                  aria-label={`Eliminar ${file.original_filename}`}
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
