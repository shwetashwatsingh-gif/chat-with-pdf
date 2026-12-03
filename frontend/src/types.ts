export interface UserProfile { user_id: number; email: string; created_at: string }
export interface DocumentItem {
  id: number
  document_id: string
  filename: string
  total_chunks: number
  total_characters: number
  created_at: string
  user_id: number
}
export interface ChatSessionItem { session_id: string; title: string | null; created_at: string }
export interface SessionsResponse {
  document_id: string
  filename: string
  total_sessions: number
  sessions: ChatSessionItem[]
}
export interface Source {
  filename: string
  document_id: string
  chunk_index: number
  content: string
  distance: number
}
export interface ChatMessage {
  role: "user" | "assistant"
  content: string
  created_at: string
  sources?: Source[]
  pending?: boolean
}
export interface MessagesResponse { session_id: string; messages: ChatMessage[] }
export interface SendMessageResponse {
  session_id: string
  document_id: string
  question: string
  answer: string
  sources: Source[]
}
