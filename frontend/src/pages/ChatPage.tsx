import { useEffect, useRef, useState } from "react"
import { Link, useNavigate, useParams } from "react-router-dom"
import { ArrowLeft, Loader2, MessageSquarePlus, Send, Trash2 } from "lucide-react"
import { toast } from "sonner"
import {
  useCreateSessionMutation, useDeleteSessionMutation, useGetMessagesQuery,
  useGetSessionsQuery, useSendMessageMutation,
} from "@/services/api"
import { getErrorMessage } from "@/lib/errors"
import { cn } from "@/lib/utils"
import { MessageBubble } from "@/components/MessageBubble"
import { ConfirmDelete } from "@/components/ConfirmDelete"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { Textarea } from "@/components/ui/textarea"

const MAX_Q = 5000

export function ChatPage() {
  const { docId = "", sessionId } = useParams()
  const navigate = useNavigate()
  const { data: sessions, isLoading: loadingSessions, isError: sessionsError } = useGetSessionsQuery(docId)
  const [createSession, { isLoading: creating }] = useCreateSessionMutation()
  const [deleteSession] = useDeleteSessionMutation()

  // Open the latest session if none is selected.
  useEffect(() => {
    if (!sessionId && sessions?.sessions.length) navigate(`/documents/${docId}/chat/${sessions.sessions[0].session_id}`, { replace: true })
  }, [sessionId, sessions, docId, navigate])

  const newChat = async () => {
    try {
      const s = await createSession(docId).unwrap()
      navigate(`/documents/${docId}/chat/${s.session_id}`)
    } catch (e) {
      toast.error(getErrorMessage(e, "Unable to create chat"))
    }
  }

  const removeSession = async (sid: string) => {
    try {
      await deleteSession({ sessionId: sid, documentId: docId }).unwrap()
      toast.success("Chat deleted")
      if (sid === sessionId) navigate(`/documents/${docId}/chat`, { replace: true })
    } catch (e) {
      toast.error(getErrorMessage(e, "Unable to delete chat"))
    }
  }

  if (sessionsError) {
    return (
      <div className="p-6 text-sm">
        Document not found or unavailable. <Link className="underline" to="/">Back to documents</Link>
      </div>
    )
  }

  return (
    <div className="flex h-full">
      <aside className="hidden w-64 shrink-0 flex-col border-r md:flex">
        <div className="space-y-2 border-b p-3">
          <Button variant="ghost" size="sm" render={<Link to="/" />}><ArrowLeft className="size-4" /> Documents</Button>
          <p className="truncate text-sm font-medium" title={sessions?.filename}>{sessions?.filename ?? "…"}</p>
          <Button className="w-full" size="sm" onClick={newChat} disabled={creating}><MessageSquarePlus className="size-4" /> New chat</Button>
        </div>
        <div className="flex-1 space-y-1 overflow-y-auto p-2">
          {loadingSessions && [0, 1, 2].map((i) => <Skeleton key={i} className="h-9" />)}
          {sessions?.sessions.map((s) => (
            <div key={s.session_id} className={cn("group flex items-center rounded-lg hover:bg-muted", s.session_id === sessionId && "bg-muted")}>
              <Link to={`/documents/${docId}/chat/${s.session_id}`} className="min-w-0 flex-1 px-3 py-2 text-sm">
                <span className="block truncate">{s.title ?? "Chat"}</span>
                <span className="block text-xs text-muted-foreground">{new Date(s.created_at).toLocaleString()}</span>
              </Link>
              <ConfirmDelete
                trigger={<Button size="icon-xs" variant="ghost" className="mr-1 opacity-0 group-hover:opacity-100" aria-label="Delete chat"><Trash2 /></Button>}
                title="Delete this chat?"
                description="All messages in this chat will be permanently deleted."
                onConfirm={() => removeSession(s.session_id)}
              />
            </div>
          ))}
          {sessions && sessions.sessions.length === 0 && <p className="p-2 text-xs text-muted-foreground">No chats yet.</p>}
        </div>
      </aside>

      {sessionId ? <ChatPanel key={sessionId} sessionId={sessionId} /> : (
        <div className="flex flex-1 flex-col items-center justify-center gap-3 text-muted-foreground">
          {loadingSessions ? <Loader2 className="animate-spin" /> : <>
            <p>Start a conversation about this document.</p>
            <Button onClick={newChat} disabled={creating}><MessageSquarePlus className="size-4" /> New chat</Button>
          </>}
        </div>
      )}
    </div>
  )
}

function ChatPanel({ sessionId }: { sessionId: string }) {
  const { data, isLoading, isError, error } = useGetMessagesQuery(sessionId)
  const [send, { isLoading: sending }] = useSendMessageMutation()
  const [text, setText] = useState("")
  const bottom = useRef<HTMLDivElement>(null)
  const count = data?.messages.length

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }) }, [count, sending])

  const submit = async () => {
    const question = text.trim()
    if (!question || sending) return
    setText("")
    try {
      await send({ sessionId, question }).unwrap()
    } catch (e) {
      setText(question)
      toast.error(getErrorMessage(e, "Unable to get an answer"))
    }
  }

  if (isError) return <div className="flex-1 p-6 text-sm text-destructive">{getErrorMessage(error, "Unable to load messages")}</div>

  return (
    <div className="flex min-w-0 flex-1 flex-col">
      <div className="flex-1 space-y-5 overflow-y-auto p-4 md:p-6">
        {isLoading && <><Skeleton className="h-12 w-2/3" /><Skeleton className="ml-auto h-12 w-1/2" /></>}
        {data?.messages.length === 0 && <p className="pt-10 text-center text-sm text-muted-foreground">Ask anything about your document.</p>}
        {data?.messages.map((m, i) => <MessageBubble key={i} message={m} />)}
        {sending && (
          <div className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="size-4 animate-spin" /> Thinking…</div>
        )}
        <div ref={bottom} />
      </div>
      <div className="border-t p-3 md:p-4">
        <div className="mx-auto flex max-w-3xl items-end gap-2">
          <Textarea
            value={text}
            maxLength={MAX_Q}
            rows={1}
            placeholder="Ask a question… (Enter to send, Shift+Enter for newline)"
            className="max-h-40 min-h-9 resize-none"
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void submit() } }}
          />
          <Button size="icon-lg" onClick={submit} disabled={sending || !text.trim()} aria-label="Send"><Send /></Button>
        </div>
        {text.length > MAX_Q * 0.9 && <p className="mx-auto mt-1 max-w-3xl text-right text-xs text-muted-foreground">{text.length}/{MAX_Q}</p>}
      </div>
    </div>
  )
}
