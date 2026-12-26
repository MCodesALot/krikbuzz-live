
import { useEffect, useState } from "react";
import { api } from "../services/api";

const TOKEN_KEY = "krikbuzz_token";

export function useAuth() {
  const [token, setToken] = useState(
    () => localStorage.getItem(TOKEN_KEY)
  );

  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(
    () => Boolean(localStorage.getItem(TOKEN_KEY))
  );

  useEffect(() => {
    if (!token) return;

    let active = true;

    async function restoreSession() {
      try {
        const currentUser = await api.me(token);

        if (active) {
          setUser(currentUser);
        }
      } catch (err) {
        if (!active) return;

        if (err.status === 401) {
          localStorage.removeItem(TOKEN_KEY);
          setToken(null);
          setUser(null);
        } else {
          console.error("Session restoration failed:", err);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    restoreSession();

    return () => {
      active = false;
    };
  }, [token]);

  function saveSession(data) {
    localStorage.setItem(TOKEN_KEY, data.token);
    setToken(data.token);
    setUser(data.user);
    setLoading(false);

    return data.user;
  }

  async function login(email, password) {
    const data = await api.login(email, password);
    return saveSession(data);
  }

  async function signup(email, password, name) {
    const data = await api.signup(email, password, name);
    return saveSession(data);
  }

  function logout() {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setLoading(false);
  }

  return {
    token,
    user,
    loading,
    isAuthenticated: Boolean(token && user),
    isAdmin: user?.role === "admin",
    login,
    signup,
    logout,
  };
}
