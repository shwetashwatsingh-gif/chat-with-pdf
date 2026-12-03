import { Bot, ChevronDown, User } from "lucide-react"
import type { ChatMessage } from "@/types"
import { cn } from "@/lib/utils"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { Badge } from "@/components/ui/badge"

export function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user"
  return (
    <div className={cn("flex gap-3", isUser && "flex-row-reverse")}>
      <div className={cn("flex size-8 shrink-0 items-center justify-center rounded-full", isUser ? "bg-primary text-primary-foreground" : "bg-muted")}>
        {isUser ? <User className="size-4" /> : <Bot className="size-4" />}
      </div>
      <div className={cn("max-w-[80%] space-y-2", isUser && "text-right")}>
        <div className={cn("rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap", isUser ? "bg-primary text-primary-foreground" : "bg-muted text-left")}>
          {message.content}
        </div>
        {!!message.sources?.length && (
          <Collapsible className="text-left">
            <CollapsibleTrigger className="group flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground">
              <ChevronDown className="size-3 transition-transform group-data-[panel-open]:rotate-180" />
              {message.sources.length} source{message.sources.length > 1 ? "s" : ""}
            </CollapsibleTrigger>
            <CollapsibleContent className="mt-2 space-y-2">
              {message.sources.map((s, i) => (
                <div key={i} className="rounded-lg border p-3 text-xs">
                  <div className="mb-1 flex items-center gap-2">
                    <Badge variant="secondary">Chunk {s.chunk_index}</Badge>
                    <span className="text-muted-foreground">distance {s.distance.toFixed(3)}</span>
                  </div>
                  <p className="line-clamp-6 whitespace-pre-wrap text-muted-foreground">{s.content}</p>
                </div>
              ))}
            </CollapsibleContent>
          </Collapsible>
        )}
      </div>
    </div>
  )
}
