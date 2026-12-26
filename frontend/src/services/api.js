
const API_BASE = "/api";

export class ApiError extends Error {
  constructor(message, status, retryAfter = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

async function request(
  path,
  { method = "GET", body, token, signal } = {}
) {
  const headers = {
    Accept: "application/json",
  };

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal,
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    let message = `Request failed (${response.status})`;

    if (typeof data?.detail === "string") {
      message = data.detail;
    } else if (Array.isArray(data?.detail)) {
      message = data.detail
        .map((error) => error.msg)
        .join(", ");
    }

    throw new ApiError(
      message,
      response.status,
      response.headers.get("Retry-After")
    );
  }

  return data;
}

const matchPath = (matchId) =>
  `/matches/${encodeURIComponent(matchId)}`;

export const api = {
  // Health
  health: () => request("/health"),

  // Authentication
  signup: (email, password, name) =>
    request("/auth/signup", {
      method: "POST",
      body: { email, password, name },
    }),

  login: (email, password) =>
    request("/auth/login", {
      method: "POST",
      body: { email, password },
    }),

  me: (token) =>
    request("/auth/me", { token }),

  // Match and ball history
  getMatches: (signal) =>
    request("/matches", { signal }),

  getBalls: (matchId, since = 0, signal) =>
    request(
      `${matchPath(matchId)}/balls?since=${since}`,
      { signal }
    ),

  // Admin simulation
  simulate: (matchId, token) =>
    request(`${matchPath(matchId)}/simulate`, {
      method: "POST",
      token,
    }),

  // Predictions
  predict: (matchId, token, innings, over, bucket) =>
    request(`${matchPath(matchId)}/predictions`, {
      method: "POST",
      token,
      body: { innings, over, bucket },
    }),

  getLeaderboard: (matchId, signal) =>
    request(`${matchPath(matchId)}/leaderboard`, {
      signal,
    }),

  // Fan chat
  getChat: (matchId, limit = 50, afterId = 0, signal) =>
    request(
      `${matchPath(matchId)}/chat?limit=${limit}&after_id=${afterId}`,
      { signal }
    ),

  sendChat: (matchId, token, text) =>
    request(`${matchPath(matchId)}/chat`, {
      method: "POST",
      token,
      body: { text },
    }),

  // Ask the Match
  ask: (matchId, token, question) =>
    request(`${matchPath(matchId)}/ask`, {
      method: "POST",
      token,
      body: { question },
    }),
};

// Supports both local development and HTTPS deployment.
export function getWebSocketUrl(matchId, since = 0) {
  const url = new URL("/ws", window.location.origin);

  url.protocol =
    window.location.protocol === "https:" ? "wss:" : "ws:";

  url.searchParams.set("matchId", matchId);
  url.searchParams.set("since", String(since));

  return url.toString();
}
