import { useNavigate } from "react-router-dom"
import { FileText, MessageSquare, Trash2 } from "lucide-react"
import { toast } from "sonner"
import { useCreateSessionMutation, useDeleteDocumentMutation, useGetDocumentsQuery } from "@/services/api"
import { getErrorMessage } from "@/lib/errors"
import { UploadDropzone } from "@/components/UploadDropzone"
import { ConfirmDelete } from "@/components/ConfirmDelete"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"

export function DocumentsPage() {
  const navigate = useNavigate()
  const { data: docs, isLoading, isError, error, refetch } = useGetDocumentsQuery()
  const [deleteDoc] = useDeleteDocumentMutation()
  const [createSession, { isLoading: creating }] = useCreateSessionMutation()

  const startChat = async (docId: string) => {
    try {
      const s = await createSession(docId).unwrap()
      navigate(`/documents/${docId}/chat/${s.session_id}`)
    } catch (e) {
      toast.error(getErrorMessage(e, "Unable to start chat"))
    }
  }

  const remove = async (docId: string) => {
    try {
      await deleteDoc(docId).unwrap()
      toast.success("Document deleted")
    } catch (e) {
      toast.error(getErrorMessage(e, "Unable to delete document"))
    }
  }

  return (
    <div className="mx-auto h-full max-w-5xl space-y-8 overflow-y-auto p-6">
      <UploadDropzone />
      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Your documents</h2>
        {isLoading && <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-36" />)}</div>}
        {isError && (
          <div className="text-sm text-destructive">
            {getErrorMessage(error, "Unable to load documents")}{" "}
            <Button variant="link" onClick={refetch}>Retry</Button>
          </div>
        )}
        {docs && docs.length === 0 && <p className="text-sm text-muted-foreground">No documents yet. Upload a PDF to get started.</p>}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {docs?.map((d) => (
            <Card key={d.document_id}>
              <CardHeader>
                <CardTitle className="flex items-start gap-2 break-all">
                  <FileText className="mt-0.5 size-4 shrink-0" /> {d.filename}
                </CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">
                {d.total_chunks} chunks · {d.total_characters.toLocaleString()} chars
                <br />{new Date(d.created_at).toLocaleString()}
              </CardContent>
              <CardFooter className="gap-2">
                <Button size="sm" disabled={creating} onClick={() => startChat(d.document_id)}>
                  <MessageSquare className="size-3.5" /> New chat
                </Button>
                <Button size="sm" variant="outline" onClick={() => navigate(`/documents/${d.document_id}/chat`)}>History</Button>
                <ConfirmDelete
                  trigger={<Button size="icon-sm" variant="ghost" aria-label="Delete document"><Trash2 className="size-4" /></Button>}
                  title="Delete this document?"
                  description="The document, its embeddings, and all its chat sessions will be permanently deleted."
                  onConfirm={() => remove(d.document_id)}
                />
              </CardFooter>
            </Card>
          ))}
        </div>
      </section>
    </div>
  )
}
