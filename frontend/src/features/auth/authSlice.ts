import { createSlice, type PayloadAction } from "@reduxjs/toolkit"

const KEY = "access_token"

const authSlice = createSlice({
  name: "auth",
  initialState: { token: localStorage.getItem(KEY) as string | null },
  reducers: {
    setToken(state, action: PayloadAction<string>) {
      state.token = action.payload
      localStorage.setItem(KEY, action.payload)
    },
    logout(state) {
      state.token = null
      localStorage.removeItem(KEY)
    },
  },
})

export const { setToken, logout } = authSlice.actions
export default authSlice.reducer
