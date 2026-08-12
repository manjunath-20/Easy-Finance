import { useState } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { BookText } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { Field, Input, Button } from "../components/Form";
import { apiErrorMessage } from "../api/client";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(username, password);
      const dest = location.state?.from || "/";
      navigate(dest, { replace: true });
    } catch (err) {
      setError(apiErrorMessage(err, "Could not log in. Check your username and password."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--paper)] paper-ruled px-4">
      <div className="w-full max-w-sm">
        <div className="flex flex-col items-center mb-8">
          <div className="w-14 h-14 rounded-full bg-[var(--ledger-green)] flex items-center justify-center mb-4 shadow-sm">
            <BookText size={26} className="text-[var(--brass-soft)]" />
          </div>
          <h1 className="font-display text-2xl text-[var(--ink)]">Easy-Finance</h1>
          <p className="text-sm text-[var(--ink-soft)] mt-1">Sign in to your ledger</p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="bg-[var(--paper-raised)] border border-[var(--paper-line)] rounded-md shadow-sm p-6 space-y-4"
        >
          <Field label="Username">
            <Input
              autoFocus
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g. admin"
              required
            />
          </Field>
          <Field label="Password">
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </Field>

          {error && (
            <p className="text-sm text-[var(--brick)] bg-[var(--brick-soft)] rounded-md px-3 py-2">
              {error}
            </p>
          )}

          <Button type="submit" disabled={loading} className="w-full justify-center">
            {loading ? "Signing in…" : "Sign in"}
          </Button>
        </form>

        <p className="text-xs text-center text-[var(--ink-soft)] mt-6">
          First time setting up? Create the admin account via{" "}
          <code className="bg-[var(--paper-line)]/50 px-1 py-0.5 rounded">/api/auth/bootstrap</code>.
        </p>
      </div>
    </div>
  );
}
