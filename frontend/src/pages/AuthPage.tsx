import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { z } from "zod"
import { Link, useNavigate } from "react-router-dom"
import { toast } from "sonner"
import { Loader2 } from "lucide-react"
import { useAppDispatch } from "@/app/hooks"
import { setToken } from "@/features/auth/authSlice"
import { useLoginMutation, useRegisterMutation } from "@/services/api"
import { getErrorMessage } from "@/lib/errors"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

const schema = z.object({
  email: z.email("Enter a valid email"),
  password: z.string().min(8, "At least 8 characters").max(72, "At most 72 characters"),
})
type Values = z.infer<typeof schema>

export function AuthPage({ mode }: { mode: "login" | "register" }) {
  const isLogin = mode === "login"
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const [login, { isLoading: loggingIn }] = useLoginMutation()
  const [register, { isLoading: registering }] = useRegisterMutation()
  const { register: field, handleSubmit, formState: { errors } } = useForm<Values>({ resolver: zodResolver(schema) })
  const busy = loggingIn || registering

  const doLogin = async (v: Values) => {
    const res = await login(v).unwrap()
    dispatch(setToken(res.access_token))
    navigate("/", { replace: true })
  }

  const onSubmit = async (v: Values) => {
    try {
      if (isLogin) return await doLogin(v)
      await register(v).unwrap()
      toast.success("Account created")
      await doLogin(v)
    } catch (e) {
      toast.error(getErrorMessage(e, isLogin ? "Login failed" : "Registration failed"))
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>{isLogin ? "Welcome back" : "Create an account"}</CardTitle>
          <CardDescription>{isLogin ? "Log in to chat with your PDFs" : "Sign up to start chatting with your PDFs"}</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="email">Email</Label>
              <Input id="email" type="email" autoComplete="email" {...field("email")} />
              {errors.email && <p className="text-xs text-destructive">{errors.email.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="password">Password</Label>
              <Input id="password" type="password" autoComplete={isLogin ? "current-password" : "new-password"} {...field("password")} />
              {errors.password && <p className="text-xs text-destructive">{errors.password.message}</p>}
            </div>
            <Button type="submit" className="w-full" disabled={busy}>
              {busy && <Loader2 className="size-4 animate-spin" />} {isLogin ? "Log in" : "Sign up"}
            </Button>
          </form>
          <p className="mt-4 text-center text-sm text-muted-foreground">
            {isLogin ? "No account? " : "Already registered? "}
            <Link className="text-foreground underline" to={isLogin ? "/register" : "/login"}>{isLogin ? "Sign up" : "Log in"}</Link>
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
