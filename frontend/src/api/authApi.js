import { api, TOKEN_KEY } from "./client";

export async function login(username, password) {
  const res = await api.post("/auth/login", { username, password });
  const token = res.data.access_token;
  localStorage.setItem(TOKEN_KEY, token);
  return token;
}

export function logout() {
  localStorage.removeItem(TOKEN_KEY);
}

export function hasToken() {
  return Boolean(localStorage.getItem(TOKEN_KEY));
}

export async function currentUser() {
  const res = await api.get("/auth/me");
  return res.data;
}
