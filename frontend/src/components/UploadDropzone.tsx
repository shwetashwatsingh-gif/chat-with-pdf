import { useRef, useState } from "react"
import { Loader2, UploadCloud } from "lucide-react"
import { toast } from "sonner"
import { useUploadDocumentMutation } from "@/services/api"
import { getErrorMessage } from "@/lib/errors"
import { cn } from "@/lib/utils"

const MAX = 10 * 1024 * 1024

export function UploadDropzone() {
  const [upload, { isLoading }] = useUploadDocumentMutation()
  const [drag, setDrag] = useState(false)
  const input = useRef<HTMLInputElement>(null)

  const handle = async (file?: File) => {
    if (!file) return
    if (!file.name.toLowerCase().endsWith(".pdf")) return void toast.error("Only PDF files are allowed")
    if (file.size === 0) return void toast.error("File is empty")
    if (file.size > MAX) return void toast.error("File size cannot exceed 10 MB")
    try {
      await upload(file).unwrap()
      toast.success(`${file.name} uploaded and processed`)
    } catch (e) {
      toast.error(getErrorMessage(e, "Upload failed"))
    } finally {
      if (input.current) input.current.value = ""
    }
  }

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDrag(true) }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => { e.preventDefault(); setDrag(false); if (!isLoading) void handle(e.dataTransfer.files[0]) }}
      onClick={() => !isLoading && input.current?.click()}
      className={cn(
        "flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed p-10 text-center transition-colors hover:bg-muted/50",
        drag && "border-primary bg-muted", isLoading && "cursor-wait opacity-70",
      )}
    >
      <input ref={input} type="file" accept="application/pdf,.pdf" hidden onChange={(e) => void handle(e.target.files?.[0])} />
      {isLoading ? <Loader2 className="size-8 animate-spin" /> : <UploadCloud className="size-8 text-muted-foreground" />}
      <p className="font-medium">{isLoading ? "Processing PDF… this can take a moment" : "Drop a PDF here or click to upload"}</p>
      <p className="text-sm text-muted-foreground">PDF only, up to 10 MB</p>
    </div>
  )
}
