import { useState } from "react";
import {
  Activity,
  AlertCircle,
  LoaderCircle,
  RefreshCw,
  Radio,
  LogIn,
  LogOut,
  UserRound,
  ShieldCheck,
  Play,
} from "lucide-react";

import { useMatch } from "./hooks/useMatch";
import { useAuth } from "./hooks/useAuth";
import { api } from "./services/api";

import Scoreboard from "./components/Scoreboard";
import BallFeed from "./components/BallFeed";
import AuthModal from "./components/AuthModal";

import PredictionPanel from "./components/PredictionPanel";
import Leaderboard from "./components/Leaderboard";
import FanChat from "./components/FanChat";
import AskMatch from "./components/AskMatch";

export default function App() {
  const {
    match,
    balls,
    loading,
    error,
    connection,
    leaderboardVersion,
    chatEvents,
    reconnectVersion,
    retry,
  } = useMatch("demo");

  const auth = useAuth();

  const [showAuth, setShowAuth] = useState(false);
  const [simulating, setSimulating] = useState(false);
  const [adminError, setAdminError] = useState("");
  const [adminMessage, setAdminMessage] = useState("");

  async function handleSimulate() {
    if (!auth.isAdmin || !match || simulating) return;

    setSimulating(true);
    setAdminError("");
    setAdminMessage("");

    try {
      await api.simulate(match.id, auth.token);
      setAdminMessage("Delivery simulated successfully.");
    } catch (err) {
      if (err.status === 401) {
        auth.logout();
        setShowAuth(true);
      }

      setAdminError(
        err.message || "Unable to simulate delivery."
      );
    } finally {
      setSimulating(false);
    }
  }

  function handleLogout() {
    auth.logout();
    setAdminError("");
    setAdminMessage("");
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-950/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-500/10">
              <Activity className="h-6 w-6 text-emerald-400" />
            </div>

            <div>
              <h1 className="text-lg font-bold sm:text-xl">
                Krikbuzz Live
              </h1>

              <p className="text-xs text-slate-400">
                Your real-time cricket match centre
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <span className="flex items-center gap-1.5 rounded-full border border-emerald-500/20 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-400">
              <Radio className="h-3.5 w-3.5" />
              DEMO
            </span>

            {auth.loading ? (
              <LoaderCircle
                aria-label="Restoring session"
                className="h-5 w-5 animate-spin text-slate-400"
              />
            ) : auth.isAuthenticated ? (
              <>
                <div className="flex items-center gap-2">
                  <div className="flex h-9 w-9 items-center justify-center rounded-full bg-slate-800">
                    <UserRound className="h-4 w-4 text-emerald-400" />
                  </div>

                  <div className="max-w-36">
                    <p className="truncate text-sm font-medium">
                      {auth.user.name}
                    </p>

                    <p className="text-xs capitalize text-slate-400">
                      {auth.user.role}
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={handleLogout}
                  className="flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-sm text-slate-300 transition hover:bg-slate-800 hover:text-white"
                >
                  <LogOut className="h-4 w-4" />
                  Log out
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={() => setShowAuth(true)}
                className="flex items-center gap-2 rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400"
              >
                <LogIn className="h-4 w-4" />
                Log in
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <div className="mb-6">
          <h2 className="text-2xl font-bold sm:text-3xl">
            Match Centre
          </h2>

          <p className="mt-1 text-sm text-slate-400">
            Follow every delivery, live scores and
            AI-assisted commentary.
          </p>
        </div>

        {/* Guest banner */}
        {!auth.loading && !auth.isAuthenticated && (
          <section className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4">
            <div>
              <p className="font-semibold text-emerald-400">
                Join the cricket action
              </p>

              <p className="mt-1 text-sm text-slate-400">
                Log in or create an account to make
                predictions, chat and ask about the match.
              </p>
            </div>

            <button
              type="button"
              onClick={() => setShowAuth(true)}
              className="rounded-lg border border-emerald-500/30 px-4 py-2 text-sm font-medium text-emerald-400 transition hover:bg-emerald-500/10"
            >
              Get started
            </button>
          </section>
        )}

        {/* Loading state */}
        {loading && (
          <div
            role="status"
            className="flex min-h-64 flex-col items-center justify-center gap-3"
          >
            <LoaderCircle className="h-8 w-8 animate-spin text-emerald-400" />

            <p className="text-sm text-slate-400">
              Loading live match...
            </p>
          </div>
        )}

        {/* Error state */}
        {error && (
          <div
            role="alert"
            className="mb-6 rounded-xl border border-red-500/20 bg-red-500/10 p-4"
          >
            <div className="flex items-center gap-2 text-red-300">
              <AlertCircle className="h-5 w-5" />
              <p>{error}</p>
            </div>

            <button
              type="button"
              onClick={retry}
              className="mt-3 flex items-center gap-2 rounded-lg bg-slate-800 px-3 py-2 text-sm hover:bg-slate-700"
            >
              <RefreshCw className="h-4 w-4" />
              Retry
            </button>
          </div>
        )}

        {!loading && match && (
          <>
            {/* Connection warning */}
            {connection !== "connected" && (
              <div
                role="status"
                className="mb-4 flex items-center gap-2 rounded-xl border border-amber-500/20 bg-amber-500/10 p-3 text-sm text-amber-300"
              >
                <LoaderCircle className="h-4 w-4 animate-spin" />

                Live connection interrupted.
                Attempting to reconnect...
              </div>
            )}

            {/* Admin controls */}
            {auth.isAuthenticated && auth.isAdmin && (
              <section className="mb-6 rounded-xl border border-violet-500/20 bg-violet-500/5 p-4">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2 text-violet-400">
                      <ShieldCheck className="h-5 w-5" />

                      <h3 className="font-semibold">
                        Administrator Controls
                      </h3>
                    </div>

                    <p className="mt-1 text-sm text-slate-400">
                      Manually generate an additional
                      delivery in the live match.
                    </p>
                  </div>

                  <button
                    type="button"
                    onClick={handleSimulate}
                    disabled={simulating}
                    className="flex items-center gap-2 rounded-lg bg-violet-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-violet-400 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {simulating ? (
                      <LoaderCircle className="h-4 w-4 animate-spin" />
                    ) : (
                      <Play className="h-4 w-4" />
                    )}

                    {simulating
                      ? "Simulating..."
                      : "Simulate ball"}
                  </button>
                </div>

                {adminError && (
                  <p
                    role="alert"
                    className="mt-3 text-sm text-red-300"
                  >
                    {adminError}
                  </p>
                )}

                {adminMessage && (
                  <p
                    role="status"
                    className="mt-3 text-sm text-emerald-400"
                  >
                    {adminMessage}
                  </p>
                )}
              </section>
            )}

           {/* Live match dashboard */}
            <div className="grid items-start gap-6 lg:grid-cols-2">
              {/* Left column */}
              <div className="min-w-0 space-y-6">
                <Scoreboard
                  match={match}
                  connection={connection}
                />

                <PredictionPanel
                  match={match}
                  balls={balls}
                  auth={auth}
                  connection={connection}
                  onLogin={() => setShowAuth(true)}
                />

                <FanChat
                  match={match}
                  auth={auth}
                  connection={connection}
                  chatEvents={chatEvents}
                  reconnectVersion={reconnectVersion}
                  onLogin={() => setShowAuth(true)}
                />
              </div>

              {/* Right column */}
              <div className="min-w-0 space-y-6">
                <BallFeed
                  balls={balls}
                  match={match}
                />

                <Leaderboard
                  match={match}
                  auth={auth}
                  leaderboardVersion={leaderboardVersion}
                />

                <AskMatch
                  match={match}
                  auth={auth}
                  onLogin={() => setShowAuth(true)}
                />
              </div>
            </div>
          </>
        )}

        {/* Empty state */}
        {!loading && !match && !error && (
          <div className="rounded-xl border border-slate-800 p-8 text-center">
            <p className="text-slate-400">
              No live match available.
            </p>

            <button
              type="button"
              onClick={retry}
              className="mt-4 rounded-lg bg-slate-800 px-4 py-2 text-sm hover:bg-slate-700"
            >
              Refresh
            </button>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="mx-auto max-w-7xl px-4 py-8 text-center text-xs text-slate-500 sm:px-6">
        Krikbuzz Live · India AI Open 2026 · Simulated
        matches · AI-assisted commentary
      </footer>

      {/* Authentication modal */}
      {showAuth && (
        <AuthModal
          auth={auth}
          onClose={() => setShowAuth(false)}
        />
      )}
    </div>
  );
}
