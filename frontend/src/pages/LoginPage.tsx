import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CheckCircle2, ShieldCheck, Sparkles, UtensilsCrossed } from 'lucide-react';
import { authApi, extractErrorMessage } from '../api/client';
import { useAppStore } from '../store/useAppStore';

export function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const setAuth = useAppStore((s) => s.setAuth);
  const navigate = useNavigate();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await authApi.login({ email, password });
      setAuth(res.data.token, res.data.user);
      navigate('/');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-2 bg-slate-50">
      <div className="hidden lg:flex flex-col justify-between bg-gradient-to-br from-orange-500 via-orange-600 to-amber-600 p-12 text-white">
        <div className="flex items-center gap-2.5 font-bold text-xl">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/20 backdrop-blur">
            <UtensilsCrossed className="h-5 w-5" />
          </span>
          <span>Twiggy Genie</span>
        </div>

        <div className="space-y-6 max-w-md">
          <h2 className="text-4xl font-extrabold leading-tight">
            Order food naturally, protected by real guardrails.
          </h2>
          <p className="text-orange-50 text-sm leading-relaxed">
            Discover curated restaurants across 6 Indian cities with AI-assisted ordering,
            verified dietary &amp; allergen checks, and live order tracking.
          </p>
          <div className="space-y-3 text-sm">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-5 w-5 text-amber-200" />
              <span>Strict Veg, Jain, Eggetarian &amp; Allergen protection</span>
            </div>
            <div className="flex items-center gap-2.5">
              <Sparkles className="h-5 w-5 text-amber-200" />
              <span>Powered by Remote MCP &amp; Google Gemini</span>
            </div>
            <div className="flex items-center gap-2.5">
              <CheckCircle2 className="h-5 w-5 text-amber-200" />
              <span>Explicit preview &amp; confirmation before every order</span>
            </div>
          </div>
        </div>

        <p className="text-xs text-orange-100">Twiggy Genie Platform • 120 Restaurants • 3,000 Dishes</p>
      </div>

      <div className="flex items-center justify-center bg-foodie-pattern p-6 sm:p-12">
        <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <div className="flex flex-col items-center text-center mb-6">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-orange-500 text-white lg:hidden">
              <UtensilsCrossed className="h-5 w-5" />
            </div>
            <h1 className="mt-3 text-2xl font-bold text-slate-900">Welcome back</h1>
            <p className="mt-1 text-sm text-slate-500">Sign in to your Twiggy Genie account</p>
          </div>

          {error && (
            <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-orange-500 focus:outline-none"
                placeholder="you@example.com"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-orange-500 focus:outline-none"
                placeholder="••••••••"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-orange-500 py-2.5 text-sm font-semibold text-white hover:bg-orange-600 disabled:opacity-50 transition"
            >
              {loading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <button
            type="button"
            onClick={() => {
              setEmail('demo@twiggygenie.com');
              setPassword('DemoPass@123');
            }}
            className="mt-3 w-full rounded-xl border border-slate-200 bg-slate-50 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100 transition"
          >
            Fill Demo Credentials (demo@twiggygenie.com)
          </button>

          <p className="mt-5 text-center text-xs text-slate-600">
            Don&apos;t have an account?{' '}
            <Link to="/register" className="font-semibold text-orange-600 hover:underline">
              Create one
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
