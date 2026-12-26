
import { useEffect, useRef, useState } from "react";
import {
  X,
  Eye,
  EyeOff,
  LoaderCircle,
  AlertCircle,
  UserRound,
} from "lucide-react";

export default function AuthModal({ auth, onClose }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const dialogRef = useRef(null);
  const isSignup = mode === "signup";

  useEffect(() => {
    const dialog = dialogRef.current;

    if (!dialog.open) {
      dialog.showModal();
    }

    return () => {
      if (dialog.open) {
        dialog.close();
      }
    };
  }, []);

  function changeMode(nextMode) {
    setMode(nextMode);
    setError("");
    setPassword("");
    setShowPassword(false);
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setSubmitting(true);

    try {
      if (isSignup) {
        await auth.signup(
          email.trim(),
          password,
          name.trim()
        );
      } else {
        await auth.login(email.trim(), password);
      }

      onClose();
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  const inputClass =
    "w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-500/20";

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="auth-title"
      onCancel={(event) => {
        event.preventDefault();
        if (!submitting) onClose();
      }}
      className="fixed inset-0 m-auto max-h-[90dvh] w-[calc(100%-2rem)] max-w-md overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6 text-slate-100 shadow-2xl backdrop:bg-black/70"
    >
      <div className="mb-6 flex items-start justify-between">
        <div>
          <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-500/10">
            <UserRound className="h-6 w-6 text-emerald-400" />
          </div>

          <h2
            id="auth-title"
            className="text-2xl font-bold"
          >
            {isSignup ? "Join Krikbuzz Live" : "Welcome back"}
          </h2>

          <p className="mt-1 text-sm text-slate-400">
            Predict, chat and enjoy the live match.
          </p>
        </div>

        <button
          type="button"
          onClick={onClose}
          disabled={submitting}
          aria-label="Close authentication dialog"
          className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white disabled:opacity-50"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="mb-6 grid grid-cols-2 gap-1 rounded-xl bg-slate-950 p-1">
        {["login", "signup"].map((item) => (
          <button
            key={item}
            type="button"
            disabled={submitting}
            aria-pressed={mode === item}
            onClick={() => changeMode(item)}
            className={`rounded-lg px-4 py-2.5 text-sm font-medium transition ${
              mode === item
                ? "bg-emerald-500 text-slate-950"
                : "text-slate-400 hover:text-white"
            }`}
          >
            {item === "login" ? "Log in" : "Sign up"}
          </button>
        ))}
      </div>

      <form
        onSubmit={handleSubmit}
        className="space-y-4"
      >
        {isSignup && (
          <div>
            <label
              htmlFor="auth-name"
              className="mb-2 block text-sm font-medium"
            >
              Name
            </label>

            <input
              id="auth-name"
              type="text"
              value={name}
              onChange={(event) =>
                setName(event.target.value)
              }
              placeholder="Your name"
              autoComplete="name"
              maxLength={100}
              required
              disabled={submitting}
              className={inputClass}
            />
          </div>
        )}

        <div>
          <label
            htmlFor="auth-email"
            className="mb-2 block text-sm font-medium"
          >
            Email address
          </label>

          <input
            id="auth-email"
            type="email"
            value={email}
            onChange={(event) =>
              setEmail(event.target.value)
            }
            placeholder="you@example.com"
            autoComplete="email"
            maxLength={255}
            required
            disabled={submitting}
            className={inputClass}
          />
        </div>

        <div>
          <label
            htmlFor="auth-password"
            className="mb-2 block text-sm font-medium"
          >
            Password
          </label>

          <div className="relative">
            <input
              id="auth-password"
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(event) =>
                setPassword(event.target.value)
              }
              placeholder="Enter your password"
              autoComplete={
                isSignup
                  ? "new-password"
                  : "current-password"
              }
              minLength={isSignup ? 8 : 1}
              maxLength={128}
              required
              disabled={submitting}
              className={`${inputClass} pr-12`}
            />

            <button
              type="button"
              onClick={() =>
                setShowPassword((value) => !value)
              }
              aria-label={
                showPassword
                  ? "Hide password"
                  : "Show password"
              }
              className="absolute right-3 top-1/2 -translate-y-1/2 rounded p-1 text-slate-400 hover:text-white"
            >
              {showPassword ? (
                <EyeOff className="h-5 w-5" />
              ) : (
                <Eye className="h-5 w-5" />
              )}
            </button>
          </div>

          {isSignup && (
            <p className="mt-2 text-xs text-slate-400">
              Use at least 8 characters.
            </p>
          )}
        </div>

        {error && (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-300"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-500 px-4 py-3 font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting && (
            <LoaderCircle className="h-5 w-5 animate-spin" />
          )}

          {submitting
            ? "Please wait..."
            : isSignup
              ? "Create account"
              : "Log in"}
        </button>
      </form>

      <p className="mt-5 text-center text-xs text-slate-500">
        Krikbuzz Live · Cricket fan community
      </p>
    </dialog>
  );
}
