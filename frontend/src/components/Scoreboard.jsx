
import { Activity, Radio, Trophy } from "lucide-react";

export default function Scoreboard({ match, connection }) {
  if (!match) return null;

  const isLive = match.status === "live";
  const isConnected = connection === "connected";

  const runsNeeded = Math.max(
    0,
    (match.target ?? 0) - match.runs
  );

  const ballsRemaining = Math.max(
    0,
    match.total_overs * 6 - match.legal_balls
  );

  return (
    <section
      aria-label="Live match scoreboard"
      className="overflow-hidden rounded-2xl border border-slate-700 bg-slate-900"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-700 px-5 py-4">
        <div className="flex items-center gap-2">
          <Radio size={17} className="text-emerald-400" />
          <span className="text-sm font-semibold text-emerald-400">
            {isLive ? "LIVE MATCH" : "MATCH COMPLETED"}
          </span>
        </div>

        <div
          role="status"
          className={`flex items-center gap-2 text-xs ${
            isConnected
              ? "text-emerald-400"
              : "text-amber-400"
          }`}
        >
          <span
            className={`h-2 w-2 rounded-full ${
              isConnected
                ? "bg-emerald-400"
                : "bg-amber-400"
            }`}
          />
          {isConnected ? "Connected" : connection}
        </div>
      </div>

      <div className="p-5 sm:p-7">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
          T20 · Demo Match #{match.cycle_id}
        </p>

        <h2 className="mt-2 text-lg font-bold text-white sm:text-xl">
          {match.team_a} vs {match.team_b}
        </h2>

        <div className="mt-6">
          <p className="text-sm font-medium text-emerald-400">
            {match.batting_team}
            {isLive ? " batting" : ""}
          </p>

          <div className="mt-1 flex flex-wrap items-baseline gap-3">
            <span className="text-5xl font-bold tracking-tight text-white sm:text-6xl">
              {match.runs}/{match.wickets}
            </span>

            <span className="text-lg text-slate-400">
              ({match.overs} overs)
            </span>
          </div>

          <p className="mt-2 text-sm text-slate-400">
            Innings {match.innings} of 2
          </p>
        </div>

        <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3">
          <Stat
            label="Current run rate"
            value={Number(match.run_rate).toFixed(2)}
          />

          <Stat
            label="Overs"
            value={`${match.overs}/${match.total_overs}`}
          />

          <Stat
            label="Wickets remaining"
            value={10 - match.wickets}
          />

          {match.innings === 2 && (
            <>
              <Stat
                label="Target"
                value={match.target ?? "—"}
              />

              <Stat
                label="Required run rate"
                value={
                  match.required_run_rate != null
                    ? Number(
                        match.required_run_rate
                      ).toFixed(2)
                    : "—"
                }
              />

              <Stat
                label="First innings"
                value={`${match.first_innings_runs}/${match.first_innings_wickets}`}
              />
            </>
          )}
        </div>

        {match.innings === 2 && isLive && (
          <div className="mt-5 flex items-center gap-3 rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-4">
            <Activity
              size={20}
              className="shrink-0 text-emerald-400"
            />

            <p className="text-sm font-medium text-emerald-300">
              {match.batting_team} need {runsNeeded} runs
              from {ballsRemaining} balls.
            </p>
          </div>
        )}

        {match.result && (
          <div
            role="status"
            className="mt-5 flex items-center gap-3 rounded-xl border border-amber-500/20 bg-amber-500/10 p-4"
          >
            <Trophy
              size={20}
              className="shrink-0 text-amber-400"
            />

            <p className="font-semibold text-amber-300">
              {match.result}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}

function Stat({ label, value }) {
  return (
    <div className="rounded-xl border border-slate-700/60 bg-slate-800/60 p-3">
      <p className="text-xs text-slate-400">{label}</p>

      <p className="mt-1 text-lg font-bold text-white">
        {value}
      </p>
    </div>
  );
}
