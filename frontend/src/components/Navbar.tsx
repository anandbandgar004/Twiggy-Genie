import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, MessageSquare, Package, Settings, UtensilsCrossed, X } from 'lucide-react';
import { useAppStore } from '../store/useAppStore';
import type { DietType } from '../types';

const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune'];
const DIETS: DietType[] = ['veg', 'nonveg', 'Jain', 'eggetarian'];
const ALLERGENS = ['dairy', 'gluten', 'soy', 'peanut', 'tree_nut', 'egg', 'shellfish'];

export function Navbar() {
  const { user, logout, updateProfile, loadingAction } = useAppStore();
  const location = useLocation();
  const navigate = useNavigate();

  const [profileOpen, setProfileOpen] = useState(false);
  const [city, setCity] = useState(user?.city || 'Bengaluru');
  const [address, setAddress] = useState(user?.address || '');
  const [diet, setDiet] = useState<DietType>(user?.diet || 'veg');
  const [allergens, setAllergens] = useState<string[]>(user?.allergens || []);
  const [budget, setBudget] = useState<number>(user?.default_budget || 500);

  const openProfile = () => {
    if (!user) return;
    setCity(user.city);
    setAddress(user.address);
    setDiet(user.diet);
    setAllergens(user.allergens);
    setBudget(user.default_budget);
    setProfileOpen(true);
  };

  const toggleAllergen = (item: string) => {
    setAllergens((prev) =>
      prev.includes(item) ? prev.filter((x) => x !== item) : [...prev, item],
    );
  };

  const handleSaveProfile = async () => {
    const ok = await updateProfile({
      city,
      address,
      diet,
      allergens,
      default_budget: Number(budget),
    });
    if (ok) {
      setProfileOpen(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <>
      <header className="sticky top-0 z-30 border-b border-orange-600/20 bg-gradient-to-r from-orange-600 via-orange-500 to-amber-500 text-white shadow-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <Link to="/" className="flex items-center gap-2 font-bold text-white">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/20 text-white backdrop-blur">
              <UtensilsCrossed className="h-4 w-4" />
            </span>
            <span className="text-lg tracking-tight">Twiggy Genie</span>
          </Link>

          {user && (
            <div className="flex items-center gap-2 sm:gap-4">
              <nav className="flex items-center gap-1 sm:gap-2">
                <Link
                  to="/"
                  className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                    location.pathname === '/'
                      ? 'bg-white text-orange-600 shadow-xs'
                      : 'text-white/90 hover:bg-white/15'
                  }`}
                >
                  <MessageSquare className="h-4 w-4" />
                  <span>Genie</span>
                </Link>
                <Link
                  to="/orders"
                  className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                    location.pathname.startsWith('/orders')
                      ? 'bg-white text-orange-600 shadow-xs'
                      : 'text-white/90 hover:bg-white/15'
                  }`}
                >
                  <Package className="h-4 w-4" />
                  <span>Orders</span>
                </Link>
              </nav>

              <button
                type="button"
                onClick={openProfile}
                className="hidden items-center gap-2 rounded-full border border-white/25 bg-white/15 px-3 py-1 text-xs text-white hover:bg-white/25 backdrop-blur md:flex"
                title="Edit dietary & delivery profile"
              >
                <span className="font-semibold">{user.city}</span>
                <span>•</span>
                <span className="capitalize">{user.diet}</span>
                {user.allergens.length > 0 && (
                  <>
                    <span>•</span>
                    <span className="rounded-full bg-rose-600/90 px-2 py-0.5 text-[11px] font-semibold">
                      No {user.allergens.join(', ')}
                    </span>
                  </>
                )}
                <Settings className="h-3.5 w-3.5 text-white/80" />
              </button>

              <button
                type="button"
                onClick={openProfile}
                className="rounded-lg border border-white/25 p-1.5 text-white hover:bg-white/15 md:hidden"
                title="Profile Settings"
              >
                <Settings className="h-4 w-4" />
              </button>

              <button
                type="button"
                onClick={handleLogout}
                className="flex items-center gap-1 rounded-lg border border-white/25 bg-white/10 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-white/20"
                title="Logout"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </div>
          )}
        </div>
      </header>

      {profileOpen && user && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Your Profile & Guardrails</h3>
              <button type="button" onClick={() => setProfileOpen(false)}>
                <X className="h-5 w-5 text-slate-400 hover:text-slate-600" />
              </button>
            </div>

            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">City</label>
                  <select
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  >
                    {CITIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Diet</label>
                  <select
                    value={diet}
                    onChange={(e) => setDiet(e.target.value as DietType)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  >
                    {DIETS.map((d) => (
                      <option key={d} value={d}>
                        {d}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Delivery Address
                </label>
                <input
                  type="text"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Default Budget (₹)
                </label>
                <input
                  type="number"
                  min={50}
                  value={budget}
                  onChange={(e) => setBudget(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Allergens to Exclude
                </label>
                <div className="flex flex-wrap gap-2">
                  {ALLERGENS.map((a) => {
                    const active = allergens.includes(a);
                    return (
                      <button
                        key={a}
                        type="button"
                        onClick={() => toggleAllergen(a)}
                        className={`rounded-full px-3 py-1 text-xs font-medium border ${
                          active
                            ? 'border-rose-500 bg-rose-50 text-rose-700'
                            : 'border-slate-200 bg-white text-slate-600'
                        }`}
                      >
                        {a}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            <div className="flex gap-3 pt-2">
              <button
                type="button"
                onClick={() => setProfileOpen(false)}
                className="flex-1 rounded-xl border border-slate-300 py-2 text-sm font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={loadingAction}
                onClick={handleSaveProfile}
                className="flex-1 rounded-xl bg-orange-500 py-2 text-sm font-semibold text-white hover:bg-orange-600 disabled:opacity-50"
              >
                {loadingAction ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
