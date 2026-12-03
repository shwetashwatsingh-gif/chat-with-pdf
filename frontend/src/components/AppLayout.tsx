import { Link, Outlet } from "react-router-dom"
import { FileText, LogOut, User } from "lucide-react"
import { useAppDispatch } from "@/app/hooks"
import { logout } from "@/features/auth/authSlice"
import { api, useGetMeQuery, useLogoutMutation } from "@/services/api"
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"

export function AppLayout() {
  const dispatch = useAppDispatch()
  const { data: me } = useGetMeQuery()
  const [logoutRequest] = useLogoutMutation()

  const handleLogout = async () => {
    // Revoke the token server-side; log out locally even if the request fails.
    await logoutRequest().unwrap().catch(() => undefined)
    dispatch(logout())
    dispatch(api.util.resetApiState())
  }

  return (
    <div className="flex h-screen flex-col">
      <header className="flex h-14 shrink-0 items-center justify-between border-b px-4">
        <Link to="/" className="flex items-center gap-2 font-semibold">
          <FileText className="size-5" /> Chat with PDF
        </Link>
        <DropdownMenu>
          <DropdownMenuTrigger className="inline-flex h-8 items-center gap-2 rounded-lg border px-3 text-sm hover:bg-muted">
            <User className="size-4" /> {me?.email ?? "Account"}
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuGroup>
              <DropdownMenuLabel>{me?.email}</DropdownMenuLabel>
            </DropdownMenuGroup>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={handleLogout}>
              <LogOut className="size-4" /> Log out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </header>
      <main className="min-h-0 flex-1"><Outlet /></main>
    </div>
  )
}

