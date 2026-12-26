
import { useEffect, useState } from "react";
import {
  Trophy,
  Medal,
  Users,
  LoaderCircle,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

import { api } from "../services/api";

function RankBadge({ rank }) {
  const colors = {
    1: "bg-amber-500/15 text-amber-400",
    2: "bg-slate-400/15 text-slate-300",
    3: "bg-orange-500/15 text-orange-400",
  };

  return (
    <div
      aria-label={`Rank ${rank}`}
      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl font-bold ${
        colors[rank] || "bg-slate-800 text-slate-400"
      }`}
    >
      {rank <= 3 ? (
        <Medal className="h-5 w-5" />
      ) : (
        rank
      )}
    </div>
  );
}

export default function Leaderboard({
  match,
  auth,
  leaderboardVersion,
}) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [retryVersion, setRetryVersion] = useState(0);

  const matchId = match.id;
  const cycleId = match.cycle_id;

  const currentData =
    data?.cycle_id === cycleId ? data : null;

  const entries = currentData?.leaderboard ?? [];
  const loading = !currentData && !error;

  const myEntry = entries.find(
    (entry) => entry.user_id === auth.user?.id
  );

  useEffect(() => {
    let active = true;
    const controller = new AbortController();

    async function fetchLeaderboard() {
      try {
        const result = await api.getLeaderboard(
          matchId,
          controller.signal
        );

        if (active) {
          setData(result);
          setError("");
        }
      } catch (err) {
        if (active && err.name !== "AbortError") {
          setError(
            err.message || "Unable to load leaderboard."
          );
        }
      }
    }

    const timer = setTimeout(fetchLeaderboard, 200);

    return () => {
      active = false;
      clearTimeout(timer);
      controller.abort();
    };
  }, [
    matchId,
    cycleId,
    leaderboardVersion,
    retryVersion,
  ]);

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      {/* Header */}
      <div className="mb-5 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-500/10">
            <Trophy className="h-5 w-5 text-amber-400" />
          </div>

          <div>
            <h3 className="text-lg font-semibold">
              Leaderboard
            </h3>

            <p className="text-xs text-slate-400">
              Match #{cycleId} · Fan rankings
            </p>
          </div>
        </div>

        <button
          type="button"
          aria-label="Refresh leaderboard"
          title="Refresh leaderboard"
          onClick={() =>
            setRetryVersion((value) => value + 1)
          }
          className="rounded-lg p-2 text-slate-400 transition hover:bg-slate-800 hover:text-white"
        >
          <RefreshCw className="h-4 w-4" />
        </button>
      </div>

      {/* Personal ranking */}
      {auth.isAuthenticated && !auth.isAdmin && (
        <div className="mb-4 grid grid-cols-3 gap-2 rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3 text-center">
          <div>
            <p className="text-xs text-slate-400">
              Your rank
            </p>

            <p className="mt-1 text-xl font-bold text-emerald-400">
              {myEntry ? `#${myEntry.rank}` : "—"}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-400">
              Points
            </p>

            <p className="mt-1 text-xl font-bold text-emerald-400">
              {myEntry?.points ?? 0}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-400">
              Correct
            </p>

            <p className="mt-1 text-xl font-bold text-emerald-400">
              {myEntry?.correct_predictions ?? 0}
            </p>
          </div>
        </div>
      )}

      {/* Loading state */}
      {loading && (
        <div
          role="status"
          className="flex min-h-36 flex-col items-center justify-center gap-3"
        >
          <LoaderCircle className="h-6 w-6 animate-spin text-amber-400" />

          <p className="text-sm text-slate-400">
            Loading rankings...
          </p>
        </div>
      )}

      {/* Error state */}
      {error && (
        <div
          role="alert"
          className="mb-4 rounded-xl border border-red-500/20 bg-red-500/10 p-3"
        >
          <div className="flex items-start gap-2 text-sm text-red-300">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>

          <button
            type="button"
            onClick={() =>
              setRetryVersion((value) => value + 1)
            }
            className="mt-3 rounded-lg bg-slate-800 px-3 py-2 text-xs hover:bg-slate-700"
          >
            Try again
          </button>
        </div>
      )}

      {/* Empty state */}
      {!loading && !error && entries.length === 0 && (
        <div className="rounded-xl border border-dashed border-slate-700 bg-slate-950 p-6 text-center">
          <Users className="mx-auto mb-3 h-8 w-8 text-slate-500" />

          <p className="font-medium text-slate-300">
            No rankings yet
          </p>

          <p className="mt-2 text-sm text-slate-400">
            Rankings appear once the first predictions
            have been settled.
          </p>
        </div>
      )}

      {/* Rankings */}
      {entries.length > 0 && (
        <div
          className="max-h-96 space-y-2 overflow-y-auto"
          tabIndex={0}
          aria-label="Fan leaderboard"
        >
          {entries.map((entry) => {
            const isCurrentUser =
              entry.user_id === auth.user?.id;

            return (
              <article
                key={entry.user_id}
                className={`flex items-center gap-3 rounded-xl border p-3 ${
                  isCurrentUser
                    ? "border-emerald-500/30 bg-emerald-500/5"
                    : "border-slate-800 bg-slate-950"
                }`}
              >
                <RankBadge rank={entry.rank} />

                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-semibold">
                    {entry.name}

                    {isCurrentUser && (
                      <span className="ml-2 text-xs text-emerald-400">
                        You
                      </span>
                    )}
                  </p>

                  <p className="mt-1 text-xs text-slate-400">
                    Rank #{entry.rank} ·{" "}
                    {entry.correct_predictions}/
                    {entry.total_predictions} correct
                  </p>
                </div>

                <div className="shrink-0 text-right">
                  <p className="text-lg font-bold text-amber-400">
                    {entry.points}
                  </p>

                  <p className="text-xs text-slate-500">
                    pts
                  </p>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Footer */}
      <div className="mt-4 flex items-center justify-between gap-2 border-t border-slate-800 pt-3 text-xs text-slate-400">
        <span>
          {entries.length}{" "}
          {entries.length === 1 ? "ranked fan" : "ranked fans"}
        </span>

        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-emerald-400" />
          Auto-updating
        </span>
      </div>

      <p className="mt-2 text-xs text-slate-500">
        Rankings reset for each new match cycle.
      </p>
    </section>
  );
}
