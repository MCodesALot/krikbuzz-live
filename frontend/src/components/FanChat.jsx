
import { useEffect, useMemo, useRef, useState } from "react";
import {
  MessageCircle,
  Send,
  ShieldCheck,
  LockKeyhole,
  LoaderCircle,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

import { api } from "../services/api";

const MAX_MESSAGES = 100;
const MAX_LENGTH = 500;

function mergeMessages(...groups) {
  const unique = new Map();

  for (const group of groups) {
    for (const message of group) {
      unique.set(message.id, message);
    }
  }

  return [...unique.values()]
    .sort((a, b) => a.id - b.id)
    .slice(-MAX_MESSAGES);
}

function formatTime(timestamp) {
  return new Date(timestamp).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function FanChat({
  match,
  auth,
  connection,
  chatEvents,
  reconnectVersion,
  onLogin,
}) {
  const [history, setHistory] = useState([]);
  const [sentMessages, setSentMessages] = useState([]);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [sendError, setSendError] = useState("");
  const [retryVersion, setRetryVersion] = useState(0);

  const scrollRef = useRef(null);
  const shouldScrollRef = useRef(true);

  const matchId = match.id;

  const messages = useMemo(
    () =>
      mergeMessages(
        history,
        sentMessages,
        chatEvents
      ).filter(
        (message) => message.match_id === matchId
      ),
    [history, sentMessages, chatEvents, matchId]
  );

  useEffect(() => {
    let active = true;
    const controller = new AbortController();

    async function loadHistory() {
      try {
        const data = await api.getChat(
          matchId,
          MAX_MESSAGES,
          0,
          controller.signal
        );

        if (active) {
          setHistory((previous) =>
            mergeMessages(previous, data.messages)
          );
          setHistoryError("");
        }
      } catch (err) {
        if (active && err.name !== "AbortError") {
          setHistoryError(
            err.message || "Unable to load chat history."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadHistory();

    return () => {
      active = false;
      controller.abort();
    };
  }, [matchId, reconnectVersion, retryVersion]);

  useEffect(() => {
    const container = scrollRef.current;

    if (container && shouldScrollRef.current) {
      container.scrollTop = container.scrollHeight;
    }
  }, [messages]);

  function handleScroll() {
    const container = scrollRef.current;

    if (!container) return;

    const distanceFromBottom =
      container.scrollHeight -
      container.scrollTop -
      container.clientHeight;

    shouldScrollRef.current = distanceFromBottom < 80;
  }

  const canSend =
    auth.isAuthenticated &&
    connection === "connected" &&
    !sending &&
    text.trim().length > 0 &&
    text.length <= MAX_LENGTH;

  async function handleSubmit(event) {
    event.preventDefault();

    if (!canSend) return;

    setSending(true);
    setSendError("");

    try {
      const message = await api.sendChat(
        matchId,
        auth.token,
        text.trim()
      );

      setSentMessages((previous) =>
        mergeMessages(previous, [message])
      );

      shouldScrollRef.current = true;
      setText("");
    } catch (err) {
      if (err.status === 401) {
        auth.logout();
        onLogin();
      }

      if (err.status === 422) {
        setSendError(
          "Your message was rejected. Please keep the conversation respectful."
        );
      } else if (err.status === 429) {
        setSendError(
          `You're sending messages too quickly. Try again in ${
            err.retryAfter || "a few"
          } seconds.`
        );
      } else if (err.status === 503) {
        setSendError(
          "AI moderation is temporarily unavailable. Please try again shortly."
        );
      } else {
        setSendError(
          err.message || "Unable to send message."
        );
      }
    } finally {
      setSending(false);
    }
  }

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      {/* Header */}
      <div className="mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-500/10">
            <MessageCircle className="h-5 w-5 text-blue-400" />
          </div>

          <div>
            <h3 className="text-lg font-semibold">
              Fan Chat
            </h3>

            <p className="text-xs text-slate-400">
              Talk cricket with other fans.
            </p>
          </div>
        </div>

        <span
          className={`flex items-center gap-1.5 text-xs ${
            connection === "connected"
              ? "text-emerald-400"
              : "text-amber-400"
          }`}
        >
          <span
            className={`h-2 w-2 rounded-full ${
              connection === "connected"
                ? "bg-emerald-400"
                : "bg-amber-400"
            }`}
          />

          {connection === "connected"
            ? "Live"
            : "Reconnecting"}
        </span>
      </div>

      {/* Moderation notice */}
      <div className="mb-4 flex items-start gap-2 rounded-xl border border-blue-500/20 bg-blue-500/5 p-3">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-blue-400" />

        <p className="text-xs leading-relaxed text-slate-400">
          AI-moderated chat. Keep conversations
          respectful. Abusive messages are blocked.
        </p>
      </div>

      {/* History error */}
      {historyError && (
        <div
          role="alert"
          className="mb-3 rounded-xl bg-red-500/10 p-3 text-sm text-red-300"
        >
          <p>{historyError}</p>

          <button
            type="button"
            onClick={() =>
              setRetryVersion((value) => value + 1)
            }
            className="mt-2 flex items-center gap-2 text-xs font-medium"
          >
            <RefreshCw className="h-3 w-3" />
            Retry loading history
          </button>
        </div>
      )}

      {/* Chat messages */}
      <div
        ref={scrollRef}
        onScroll={handleScroll}
        role="log"
        aria-label="Fan chat messages"
        aria-live="polite"
        tabIndex={0}
        className="h-80 space-y-3 overflow-y-auto rounded-xl border border-slate-800 bg-slate-950 p-3"
      >
        {loading && messages.length === 0 ? (
          <div
            role="status"
            className="flex h-full flex-col items-center justify-center gap-3"
          >
            <LoaderCircle className="h-6 w-6 animate-spin text-blue-400" />

            <p className="text-sm text-slate-400">
              Loading messages...
            </p>
          </div>
        ) : messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <MessageCircle className="mb-3 h-8 w-8 text-slate-600" />

            <p className="text-sm font-medium text-slate-300">
              No messages yet
            </p>

            <p className="mt-1 text-xs text-slate-500">
              Start the conversation!
            </p>
          </div>
        ) : (
          messages.map((message) => {
            const isOwn =
              message.user_id === auth.user?.id;

            return (
              <article
                key={message.id}
                className={`flex ${
                  isOwn ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`min-w-0 max-w-[90%] rounded-xl border px-3 py-2.5 ${
                    isOwn
                      ? "border-emerald-500/20 bg-emerald-500/10"
                      : "border-slate-800 bg-slate-900"
                  }`}
                >
                  <div className="mb-1 flex flex-wrap items-center gap-x-2 gap-y-1">
                    <span
                      className={`break-all text-xs font-semibold ${
                        isOwn
                          ? "text-emerald-400"
                          : "text-blue-400"
                      }`}
                    >
                      {isOwn ? "You" : message.name}
                    </span>

                    <time
                      dateTime={message.created_at}
                      className="text-xs text-slate-500"
                    >
                      {formatTime(message.created_at)}
                    </time>
                  </div>

                  <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-slate-200">
                    {message.text}
                  </p>
                </div>
              </article>
            );
          })
        )}
      </div>

      {/* Message composer */}
      {!auth.isAuthenticated ? (
        <div className="mt-4 rounded-xl border border-slate-800 bg-slate-950 p-4 text-center">
          <LockKeyhole className="mx-auto mb-2 h-5 w-5 text-slate-400" />

          <p className="text-sm text-slate-300">
            Log in to join the conversation.
          </p>

          <button
            type="button"
            onClick={onLogin}
            className="mt-3 rounded-lg bg-blue-500 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-400"
          >
            Log in to chat
          </button>
        </div>
      ) : (
        <form
          onSubmit={handleSubmit}
          className="mt-4 space-y-3"
        >
          <label
            htmlFor="fan-chat-message"
            className="sr-only"
          >
            Your chat message
          </label>

          <textarea
            id="fan-chat-message"
            value={text}
            onChange={(event) =>
              setText(event.target.value)
            }
            placeholder="Share your thoughts on the match..."
            maxLength={MAX_LENGTH}
            rows={2}
            disabled={sending}
            className="w-full resize-none rounded-xl border border-slate-700 bg-slate-950 px-3 py-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
          />

          <div className="flex items-center justify-between gap-3">
            <span className="text-xs text-slate-500">
              {text.length}/{MAX_LENGTH} characters
            </span>

            <button
              type="submit"
              disabled={!canSend}
              className="flex items-center gap-2 rounded-lg bg-blue-500 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-400 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {sending ? (
                <LoaderCircle className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}

              {sending ? "Checking..." : "Send"}
            </button>
          </div>

          {sendError && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-300"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{sendError}</span>
            </div>
          )}

          {connection !== "connected" && (
            <p
              role="status"
              className="text-xs text-amber-400"
            >
              Sending is paused until the live
              connection recovers.
            </p>
          )}
        </form>
      )}

      {/* Footer */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-3 text-xs text-slate-500">
        <span>Maximum 5 messages per 10 seconds</span>
        <span>{messages.length} recent messages</span>
      </div>
    </section>
  );
}
