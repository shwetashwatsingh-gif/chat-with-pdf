import { createApi, fetchBaseQuery, type BaseQueryFn, type FetchArgs, type FetchBaseQueryError } from "@reduxjs/toolkit/query/react"
import { logout } from "@/features/auth/authSlice"
import type {
  ChatMessage, DocumentItem, MessagesResponse, SendMessageResponse,
  SessionsResponse, UserProfile,
} from "@/types"

const rawBaseQuery = fetchBaseQuery({
  baseUrl: import.meta.env.VITE_API_URL ?? "http://localhost:8000",
  prepareHeaders: (headers, { getState }) => {
    const token = (getState() as { auth: { token: string | null } }).auth.token
    if (token) headers.set("Authorization", `Bearer ${token}`)
    return headers
  },
})

const baseQuery: BaseQueryFn<string | FetchArgs, unknown, FetchBaseQueryError> = async (args, api, extra) => {
  const result = await rawBaseQuery(args, api, extra)
  const url = typeof args === "string" ? args : args.url
  // Expired/invalid token on a protected call -> log out (login's own 401 is a bad password).
  if (result.error?.status === 401 && url !== "/login") api.dispatch(logout())
  return result
}

export const api = createApi({
  reducerPath: "api",
  baseQuery,
  tagTypes: ["Me", "Document", "Session", "Messages"],
  endpoints: (build) => ({
    register: build.mutation<{ message: string; user_id: number; email: string }, { email: string; password: string }>({
      query: (body) => ({ url: "/register", method: "POST", body }),
    }),
    login: build.mutation<{ access_token: string; token_type: string }, { email: string; password: string }>({
      query: (body) => ({ url: "/login", method: "POST", body }),
    }),
    logout: build.mutation<{ message: string }, void>({
      query: () => ({ url: "/logout", method: "POST" }),
    }),
    getMe: build.query<UserProfile, void>({
      query: () => "/me",
      providesTags: ["Me"],
    }),

    getDocuments: build.query<DocumentItem[], void>({
      query: () => "/documents",
      providesTags: (r) => [
        { type: "Document", id: "LIST" },
        ...(r ?? []).map((d) => ({ type: "Document" as const, id: d.document_id })),
      ],
    }),
    getDocument: build.query<DocumentItem, string>({
      query: (id) => `/document/${id}`,
      providesTags: (_r, _e, id) => [{ type: "Document", id }],
    }),
    uploadDocument: build.mutation<unknown, File>({
      query: (file) => {
        const body = new FormData()
        body.append("file", file)
        return { url: "/upload-file", method: "POST", body }
      },
      invalidatesTags: [{ type: "Document", id: "LIST" }],
    }),
    deleteDocument: build.mutation<unknown, string>({
      query: (id) => ({ url: `/documents/${id}`, method: "DELETE" }),
      invalidatesTags: [{ type: "Document", id: "LIST" }, "Session"],
    }),

    getSessions: build.query<SessionsResponse, string>({
      query: (docId) => `/documents/${docId}/chat-sessions`,
      providesTags: (_r, _e, docId) => [{ type: "Session", id: docId }],
    }),
    createSession: build.mutation<{ session_id: string; document_id: string; title: string; created_at: string }, string>({
      query: (document_id) => ({ url: "/chat-sessions", method: "POST", body: { document_id } }),
      invalidatesTags: (_r, _e, docId) => [{ type: "Session", id: docId }],
    }),
    deleteSession: build.mutation<unknown, { sessionId: string; documentId: string }>({
      query: ({ sessionId }) => ({ url: `/chat-sessions/${sessionId}`, method: "DELETE" }),
      invalidatesTags: (_r, _e, { documentId }) => [{ type: "Session", id: documentId }],
    }),

    getMessages: build.query<MessagesResponse, string>({
      query: (sid) => `/chat-sessions/${sid}/messages`,
      providesTags: (_r, _e, sid) => [{ type: "Messages", id: sid }],
    }),
    sendMessage: build.mutation<SendMessageResponse, { sessionId: string; question: string }>({
      query: ({ sessionId, question }) => ({
        url: `/chat-session/${sessionId}/messages`,
        method: "POST",
        body: { question },
      }),
      // Optimistically show the question, then attach the answer + sources (sources aren't persisted by the backend).
      async onQueryStarted({ sessionId, question }, { dispatch, queryFulfilled }) {
        const now = new Date().toISOString()
        const patch = dispatch(
          api.util.updateQueryData("getMessages", sessionId, (draft) => {
            draft.messages.push({ role: "user", content: question, created_at: now })
          }),
        )
        try {
          const { data } = await queryFulfilled
          const answer: ChatMessage = {
            role: "assistant", content: data.answer, created_at: new Date().toISOString(), sources: data.sources,
          }
          dispatch(
            api.util.updateQueryData("getMessages", sessionId, (draft) => {
              draft.messages.push(answer)
            }),
          )
        } catch {
          patch.undo()
        }
      },
    }),
  }),
})

export const {
  useRegisterMutation, useLoginMutation, useLogoutMutation, useGetMeQuery,
  useGetDocumentsQuery, useGetDocumentQuery, useUploadDocumentMutation, useDeleteDocumentMutation,
  useGetSessionsQuery, useCreateSessionMutation, useDeleteSessionMutation,
  useGetMessagesQuery, useSendMessageMutation,
} = api
