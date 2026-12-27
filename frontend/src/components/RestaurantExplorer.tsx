import { useEffect, useState } from 'react';
import { Search } from 'lucide-react';
import { extractErrorMessage, restaurantsApi } from '../api/client';
import { useAppStore } from '../store/useAppStore';
import type { Restaurant } from '../types';
import { RestaurantCard } from './RestaurantCard';

const CUISINES = [
  'All',
  'South Indian',
  'North Indian',
  'Chinese',
  'Biryani',
  'Street Food',
  'Healthy',
  'Seafood',
  'Desserts',
];

export function RestaurantExplorer() {
  const { user, setSelectedRestaurant } = useAppStore();
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cuisine, setCuisine] = useState('All');
  const [search, setSearch] = useState('');
  const [maxEta, setMaxEta] = useState<string>('');

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await restaurantsApi.search({
          cuisine: cuisine === 'All' ? undefined : cuisine,
          q: search.trim() || undefined,
          max_eta: maxEta ? Number(maxEta) : undefined,
        });
        if (active) setRestaurants(res.data.restaurants);
      } catch (err) {
        if (active) setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [cuisine, search, maxEta, user?.city, user?.diet, user?.allergens]);

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={`Search restaurants in ${user?.city || 'your city'}...`}
            className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs focus:border-orange-500 focus:outline-none"
          />
        </div>
        <select
          value={maxEta}
          onChange={(e) => setMaxEta(e.target.value)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs"
        >
          <option value="">Any ETA</option>
          <option value="25">Under 25 mins</option>
          <option value="35">Under 35 mins</option>
          <option value="45">Under 45 mins</option>
        </select>
      </div>

      <div className="flex gap-1.5 overflow-x-auto pb-1">
        {CUISINES.map((c) => (
          <button
            key={c}
            type="button"
            onClick={() => setCuisine(c)}
            className={`shrink-0 rounded-full px-3 py-1 text-xs font-medium border transition ${
              cuisine === c
                ? 'border-orange-500 bg-orange-500 text-white'
                : 'border-slate-200 bg-white text-slate-600 hover:border-orange-300'
            }`}
          >
            {c}
          </button>
        ))}
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-2xl bg-slate-200/60 animate-pulse" />
          ))}
        </div>
      ) : restaurants.length === 0 ? (
        <p className="py-12 text-center text-sm text-slate-500">
          No open restaurants match your filters and dietary/allergen profile.
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {restaurants.map((r) => (
            <RestaurantCard
              key={r.restaurant_id}
              restaurant={r}
              onSelect={(rest) => setSelectedRestaurant(rest)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
