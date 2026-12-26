
import { useState } from "react";
import {
  Sparkles,
  Send,
  LoaderCircle,
  AlertCircle,
  LockKeyhole,
  ShieldCheck,
  MessageCircle,
  Clock,
} from "lucide-react";

import { api } from "../services/api";

const MAX_LENGTH = 500;
const MAX_HISTORY = 10;

const SUGGESTED_QUESTIONS = [
  "What is the current score?",
  "How many sixes have been hit?",
  "What happened on the last ball?",
  "What is the current run rate?",
];

export default function AskMatch({
  match,
  auth,
  onLogin,
}) {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState([]);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");

  const visibleHistory = history.filter(
    (item) =>
      item.userId === auth.user?.id &&
      item.matchId === match.id
  );

  async function askQuestion(value) {
    const trimmed = value.trim();

    if (!auth.isAuthenticated) {
      onLogin();
      return;
    }

    if (
      asking ||
      !trimmed ||
      trimmed.length > MAX_LENGTH
    ) {
      return;
    }

    setAsking(true);
    setError("");

    const userId = auth.user.id;
    const matchId = match.id;
    const cycleId = match.cycle_id;

    try {
      const data = await api.ask(
        matchId,
        auth.token,
        trimmed
      );

      const entry = {
        id: crypto.randomUUID(),
        userId,
        matchId,
        cycleId,
        question: trimmed,
        answer: data.answer,
        timestamp: new Date().toISOString(),
      };

      setHistory((previous) =>
        [...previous, entry].slice(-MAX_HISTORY)
      );

      setQuestion("");
    } catch (err) {
      if (err.status === 401) {
        auth.logout();
        onLogin();
      }

      if (err.status === 429) {
        setError(
          `Question limit reached. Try again in ${
            err.retryAfter || "a few"
          } seconds.`
        );
      } else if (err.status === 503) {
        setError(
          "The AI service is temporarily unavailable. Please try again shortly."
        );
      } else {
        setError(
          err.message || "Unable to answer your question."
        );
      }
    } finally {
      setAsking(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    askQuestion(question);
  }

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      {/* Header */}
      <div className="mb-4 flex items-center gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-500/10">
          <Sparkles className="h-5 w-5 text-violet-400" />
        </div>

        <div>
          <h3 className="text-lg font-semibold">
            Ask the Match
          </h3>

          <p className="text-xs text-slate-400">
            Your AI-assisted cricket companion
          </p>
        </div>
      </div>

      {/* Grounding notice */}
      <div className="mb-4 flex items-start gap-2 rounded-xl border border-violet-500/20 bg-violet-500/5 p-3">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-violet-400" />

        <p className="text-xs leading-relaxed text-slate-400">
          Answers are grounded in recorded match
          data. External cricket information,
          player-level statistics and future
          predictions are not supported.
        </p>
      </div>

      {/* Authentication restriction */}
      {!auth.isAuthenticated ? (
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-5 text-center">
          <LockKeyhole className="mx-auto mb-3 h-6 w-6 text-slate-400" />

          <p className="text-sm text-slate-300">
            Log in to ask questions about the match.
          </p>

          <button
            type="button"
            onClick={onLogin}
            className="mt-3 rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold text-white hover:bg-violet-500"
          >
            Log in to ask
          </button>
        </div>
      ) : (
        <>
          {/* Suggested questions */}
          <div className="mb-4">
            <p className="mb-2 text-xs font-medium text-slate-400">
              Try asking
            </p>

            <div className="grid gap-2 sm:grid-cols-2">
              {SUGGESTED_QUESTIONS.map((item) => (
                <button
                  key={item}
                  type="button"
                  disabled={asking}
                  onClick={() => {
                    setQuestion(item);
                    askQuestion(item);
                  }}
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-left text-xs leading-relaxed text-slate-300 transition hover:border-violet-500/50 hover:text-violet-300 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          {/* Question and answer history */}
          <div
            role="log"
            aria-label="Match questions and answers"
            aria-live="polite"
            tabIndex={0}
            className="mb-4 max-h-96 space-y-4 overflow-y-auto rounded-xl border border-slate-800 bg-slate-950 p-3"
          >
            {visibleHistory.length === 0 && !asking && (
              <div className="py-6 text-center">
                <MessageCircle className="mx-auto mb-3 h-8 w-8 text-slate-600" />

                <p className="text-sm text-slate-300">
                  Curious about the match?
                </p>

                <p className="mt-1 text-xs text-slate-500">
                  Ask a question to get started.
                </p>
              </div>
            )}

            {[...visibleHistory]
              .reverse()
              .map((item) => (
                <article
                  key={item.id}
                  className="space-y-2"
                >
                  {/* User question */}
                  <div className="rounded-xl border border-slate-700 bg-slate-800 p-3">
                    <p className="mb-1 text-xs font-semibold text-slate-400">
                      You
                    </p>

                    <p className="break-words text-sm text-slate-100">
                      {item.question}
                    </p>
                  </div>

                  {/* Grounded answer */}
                  <div className="rounded-xl border border-violet-500/20 bg-violet-500/5 p-3">
                    <div className="mb-2 flex items-center gap-2">
                      <Sparkles className="h-4 w-4 text-violet-400" />

                      <span className="text-xs font-semibold text-violet-400">
                        Match Assistant
                      </span>
                    </div>

                    <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-slate-200">
                      {item.answer}
                    </p>

                    <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <Clock className="h-3 w-3" />

                      <span>
                        {new Date(
                          item.timestamp
                        ).toLocaleTimeString([], {
                          hour: "2-digit",
                          minute: "2-digit",
                          second: "2-digit",
                        })}
                      </span>

                      <span>·</span>

                      <span>
                        Requested in match #{item.cycleId}
                      </span>
                    </div>
                  </div>
                </article>
              ))}

            {asking && (
              <div
                role="status"
                className="flex items-center gap-3 rounded-xl bg-violet-500/5 p-3"
              >
                <LoaderCircle className="h-5 w-5 shrink-0 animate-spin text-violet-400" />

                <p className="text-sm text-violet-300">
                  Checking the latest match data...
                </p>
              </div>
            )}
          </div>

          {/* Custom question */}
          <form
            onSubmit={handleSubmit}
            className="space-y-3"
          >
            <label
              htmlFor="match-question"
              className="sr-only"
            >
              Your question about the match
            </label>

            <textarea
              id="match-question"
              value={question}
              onChange={(event) =>
                setQuestion(event.target.value)
              }
              placeholder="Ask anything about the current match..."
              rows={2}
              maxLength={MAX_LENGTH}
              disabled={asking}
              className="w-full resize-none rounded-xl border border-slate-700 bg-slate-950 px-3 py-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-500/20"
            />

            <div className="flex items-center justify-between gap-3">
              <span className="text-xs text-slate-500">
                {question.length}/{MAX_LENGTH} characters
              </span>

              <button
                type="submit"
                disabled={asking || !question.trim()}
                className="flex items-center gap-2 rounded-lg bg-violet-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {asking ? (
                  <LoaderCircle className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}

                {asking ? "Thinking..." : "Ask"}
              </button>
            </div>
          </form>

          {/* Error feedback */}
          {error && (
            <div
              role="alert"
              className="mt-3 flex items-start gap-2 rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-300"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}
        </>
      )}

      {/* Footer */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-3 text-xs text-slate-500">
        <span>AI-assisted · Grounded answers</span>
        <span>3 questions per minute</span>
      </div>
    </section>
  );
}
