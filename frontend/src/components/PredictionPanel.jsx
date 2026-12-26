
import { useState } from "react";
import {
  Target,
  LockKeyhole,
  CheckCircle2,
  AlertCircle,
  LoaderCircle,
  Trophy,
} from "lucide-react";

import { api } from "../services/api";

const BUCKETS = [
  {
    value: "0-5",
    label: "0–5",
    description: "Low scoring",
  },
  {
    value: "6-10",
    label: "6–10",
    description: "Moderate",
  },
  {
    value: "11+",
    label: "11+",
    description: "High scoring",
  },
];

function getPredictableOver(match, balls) {
  if (!match || match.status !== "live") {
    return null;
  }

  const currentOver =
    Math.floor(match.legal_balls / 6) + 1;

  const overStarted = balls.some(
    (ball) =>
      ball.cycle_id === match.cycle_id &&
      ball.innings === match.innings &&
      ball.over === currentOver
  );

  const nextOver = overStarted
    ? currentOver + 1
    : currentOver;

  return nextOver <= match.total_overs
    ? nextOver
    : null;
}

export default function PredictionPanel({
  match,
  balls,
  auth,
  connection,
  onLogin,
}) {
  const [selection, setSelection] = useState(null);
  const [submitted, setSubmitted] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const predictableOver = getPredictableOver(
    match,
    balls
  );

  const predictionKey = [
    auth.user?.id ?? "guest",
    match.id,
    match.cycle_id,
    match.innings,
    predictableOver,
  ].join(":");

  const selectedBucket =
    selection?.key === predictionKey
      ? selection.bucket
      : null;

  const existingPrediction =
    submitted[predictionKey];

  const currentFeedback =
    feedback?.key === predictionKey
      ? feedback
      : null;

  const canPredict =
    auth.isAuthenticated &&
    !auth.isAdmin &&
    connection === "connected" &&
    predictableOver !== null &&
    !existingPrediction &&
    !submitting;

  async function handleSubmit() {
    if (!canPredict || !selectedBucket) return;

    const requestKey = predictionKey;

    setSubmitting(true);
    setFeedback(null);

    try {
      const prediction = await api.predict(
        match.id,
        auth.token,
        match.innings,
        predictableOver,
        selectedBucket
      );

      setSubmitted((previous) => ({
        ...previous,
        [requestKey]: prediction.bucket,
      }));

      setFeedback({
        key: requestKey,
        type: "success",
        message: `Prediction submitted for over ${prediction.over}.`,
      });
    } catch (err) {
      if (err.status === 401) {
        auth.logout();
        onLogin();
      }

      if (
        err.status === 409 &&
        err.message
          .toLowerCase()
          .includes("already predicted")
      ) {
        setSubmitted((previous) => ({
          ...previous,
          [requestKey]: "submitted",
        }));
      }

      setFeedback({
        key: requestKey,
        type: "error",
        message:
          err.message || "Unable to submit prediction.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <div className="mb-5 flex items-center gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-500/10">
          <Target className="h-5 w-5 text-amber-400" />
        </div>

        <div>
          <h3 className="text-lg font-semibold">
            Predict the Over
          </h3>

          <p className="text-xs text-slate-400">
            Make your prediction and earn points.
          </p>
        </div>
      </div>

      {!auth.isAuthenticated ? (
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-5 text-center">
          <LockKeyhole className="mx-auto mb-3 h-6 w-6 text-slate-400" />

          <p className="text-sm text-slate-300">
            Log in to participate in predictions.
          </p>

          <button
            type="button"
            onClick={onLogin}
            className="mt-4 rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
          >
            Log in to predict
          </button>
        </div>
      ) : auth.isAdmin ? (
        <p className="rounded-xl bg-slate-950 p-4 text-sm text-slate-400">
          Predictions are available to fan accounts only.
        </p>
      ) : predictableOver === null ? (
        <p
          role="status"
          className="rounded-xl bg-slate-950 p-4 text-sm text-slate-400"
        >
          No upcoming over is available. Predictions
          will reopen when the next eligible over begins
          approaching.
        </p>
      ) : (
        <>
          <div className="mb-4 rounded-xl border border-amber-500/20 bg-amber-500/5 p-3">
            <p className="text-xs font-medium uppercase tracking-wide text-amber-400">
              Predictions open
            </p>

            <p className="mt-1 font-semibold">
              Innings {match.innings} · Over{" "}
              {predictableOver}
            </p>

            <p className="mt-1 text-xs text-slate-400">
              Locks when the first delivery of this
              over is bowled.
            </p>
          </div>

          {connection !== "connected" && (
            <p
              role="status"
              className="mb-3 text-sm text-amber-300"
            >
              Waiting for the live connection to recover.
            </p>
          )}

          {existingPrediction ? (
            <div
              role="status"
              className="rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-4"
            >
              <div className="flex items-center gap-2 text-emerald-400">
                <CheckCircle2 className="h-5 w-5" />

                <p className="font-semibold">
                  Prediction locked in
                </p>
              </div>

              <p className="mt-2 text-sm text-slate-300">
                {existingPrediction === "submitted"
                  ? "You have already predicted this over."
                  : `Your prediction: ${existingPrediction} runs`}
              </p>

              <p className="mt-1 text-xs text-slate-400">
                Points are awarded automatically when
                the over finishes or the innings ends.
              </p>
            </div>
          ) : (
            <>
              <p className="mb-3 text-sm font-medium">
                How many runs will be scored?
              </p>

              <div
                role="group"
                aria-label="Predicted runs"
                className="grid grid-cols-3 gap-2"
              >
                {BUCKETS.map((bucket) => (
                  <button
                    key={bucket.value}
                    type="button"
                    disabled={!canPredict}
                    aria-pressed={
                      selectedBucket === bucket.value
                    }
                    onClick={() =>
                      setSelection({
                        key: predictionKey,
                        bucket: bucket.value,
                      })
                    }
                    className={`rounded-xl border p-3 text-center transition disabled:cursor-not-allowed disabled:opacity-50 ${
                      selectedBucket === bucket.value
                        ? "border-amber-400 bg-amber-500/15 text-amber-300"
                        : "border-slate-700 bg-slate-950 text-slate-200 hover:border-slate-500"
                    }`}
                  >
                    <span className="block text-xl font-bold">
                      {bucket.label}
                    </span>

                    <span className="mt-1 block text-xs text-slate-400">
                      {bucket.description}
                    </span>
                  </button>
                ))}
              </div>

              <button
                type="button"
                onClick={handleSubmit}
                disabled={
                  !canPredict || !selectedBucket
                }
                className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-amber-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {submitting ? (
                  <LoaderCircle className="h-4 w-4 animate-spin" />
                ) : (
                  <Target className="h-4 w-4" />
                )}

                {submitting
                  ? "Submitting..."
                  : "Submit prediction"}
              </button>
            </>
          )}

          {currentFeedback?.type === "error" && (
            <div
              role="alert"
              className="mt-3 flex items-start gap-2 rounded-xl bg-red-500/10 p-3 text-sm text-red-300"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{currentFeedback.message}</span>
            </div>
          )}
        </>
      )}

      <div className="mt-5 border-t border-slate-800 pt-4">
        <div className="mb-3 flex items-center gap-2 text-sm font-medium text-slate-300">
          <Trophy className="h-4 w-4 text-amber-400" />
          Scoring rules
        </div>

        <div className="grid grid-cols-3 gap-2 text-center">
          <div className="rounded-lg bg-emerald-500/10 p-2">
            <p className="font-bold text-emerald-400">
              +10
            </p>
            <p className="text-xs text-slate-400">
              Correct
            </p>
          </div>

          <div className="rounded-lg bg-amber-500/10 p-2">
            <p className="font-bold text-amber-400">
              +3
            </p>
            <p className="text-xs text-slate-400">
              Adjacent
            </p>
          </div>

          <div className="rounded-lg bg-slate-800 p-2">
            <p className="font-bold text-slate-300">
              0
            </p>
            <p className="text-xs text-slate-400">
              Incorrect
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
