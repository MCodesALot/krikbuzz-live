
import { Activity, MessageSquare } from "lucide-react";

function getBallAppearance(ball) {
  if (ball.is_wicket) {
    return {
      label: "W",
      description: "Wicket",
      style: "bg-red-500/20 text-red-300 border-red-500/30",
    };
  }

  if (ball.extra_type === "wide") {
    return {
      label: "Wd",
      description: "Wide",
      style: "bg-amber-500/20 text-amber-300 border-amber-500/30",
    };
  }

  if (ball.extra_type === "no_ball") {
    return {
      label: "Nb",
      description: "No-ball",
      style: "bg-amber-500/20 text-amber-300 border-amber-500/30",
    };
  }

  if (ball.runs === 6) {
    return {
      label: "6",
      description: "Six runs",
      style: "bg-violet-500/20 text-violet-300 border-violet-500/30",
    };
  }

  if (ball.runs === 4) {
    return {
      label: "4",
      description: "Four runs",
      style: "bg-emerald-500/20 text-emerald-300 border-emerald-500/30",
    };
  }

  return {
    label: String(ball.runs),
    description: `${ball.runs} runs`,
    style: "bg-slate-700 text-slate-200 border-slate-600",
  };
}

function BallBadge({ ball }) {
  const appearance = getBallAppearance(ball);

  return (
    <span
      title={appearance.description}
      aria-label={appearance.description}
      className={`inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border text-sm font-bold ${appearance.style}`}
    >
      {appearance.label}
    </span>
  );
}

export default function BallFeed({ balls, match }) {
  const currentInningsBalls = balls.filter(
    (ball) =>
      ball.cycle_id === match?.cycle_id &&
      ball.innings === match?.innings
  );

  const recentBalls = currentInningsBalls.slice(-12);

  const latestBalls = [...balls].reverse();

  return (
    <section
      aria-label="Ball-by-ball commentary"
      className="overflow-hidden rounded-2xl border border-slate-700 bg-slate-900"
    >
      <div className="flex items-center gap-2 border-b border-slate-700 px-5 py-4">
        <Activity
          size={19}
          className="text-emerald-400"
        />

        <h2 className="font-bold text-white">
          Ball-by-ball
        </h2>
      </div>

      <div className="border-b border-slate-700 p-5">
        <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Recent deliveries
        </p>

        {recentBalls.length === 0 ? (
          <p className="text-sm text-slate-400">
            Waiting for the first delivery...
          </p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {recentBalls.map((ball) => (
              <BallBadge key={ball.seq} ball={ball} />
            ))}
          </div>
        )}
      </div>

      <div className="flex items-center gap-2 px-5 pb-2 pt-4">
        <MessageSquare
          size={16}
          className="text-slate-400"
        />

        <h3 className="text-sm font-semibold text-slate-300">
          Live commentary
        </h3>
      </div>

      {latestBalls.length === 0 ? (
        <div className="p-8 text-center text-sm text-slate-400">
          Commentary will appear as deliveries are bowled.
        </div>
      ) : (
        <div
          tabIndex={0}
          aria-label="Recent commentary, newest first"
          className="max-h-[460px] overflow-y-auto focus-visible:outline-2 focus-visible:outline-emerald-400"
        >
          {latestBalls.map((ball) => (
            <article
              key={ball.seq}
              className="flex gap-3 border-b border-slate-800 px-5 py-4 last:border-b-0"
            >
              <BallBadge ball={ball} />

              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-1">
                  <span className="text-xs font-semibold text-slate-400">
                    {ball.over - 1}.{ball.ball_number}
                    {" · "}
                    Innings {ball.innings}
                    {" · "}
                    Match #{ball.cycle_id}
                  </span>

                  <span className="text-xs font-medium text-slate-300">
                    {ball.total_runs}/{ball.total_wickets}
                  </span>
                </div>

                <p className="mt-1 break-words text-sm leading-relaxed text-slate-200">
                  {ball.commentary ||
                    `${getBallAppearance(ball).description} — ${ball.batting_team} are ${ball.total_runs}/${ball.total_wickets}.`}
                </p>
              </div>
            </article>
          ))}
        </div>
      )}

      <div className="border-t border-slate-700 px-5 py-3 text-xs text-slate-500">
        Showing the latest {balls.length} deliveries
      </div>
    </section>
  );
}
