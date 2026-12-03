import { createBrowserRouter, Navigate, RouterProvider } from "react-router-dom"
import { ProtectedRoute, PublicOnlyRoute } from "@/components/ProtectedRoute"
import { AppLayout } from "@/components/AppLayout"
import { AuthPage } from "@/pages/AuthPage"
import { DocumentsPage } from "@/pages/DocumentsPage"
import { ChatPage } from "@/pages/ChatPage"

const router = createBrowserRouter([
  {
    element: <PublicOnlyRoute />,
    children: [
      { path: "/login", element: <AuthPage mode="login" /> },
      { path: "/register", element: <AuthPage mode="register" /> },
    ],
  },
  {
    element: <ProtectedRoute />,
    children: [{
      element: <AppLayout />,
      children: [
        { path: "/", element: <DocumentsPage /> },
        { path: "/documents/:docId/chat/:sessionId?", element: <ChatPage /> },
      ],
    }],
  },
  { path: "*", element: <Navigate to="/" replace /> },
])

export default function App() {
  return <RouterProvider router={router} />
}
