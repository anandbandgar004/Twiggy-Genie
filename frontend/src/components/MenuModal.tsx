import { useEffect, useState } from 'react';
import { Clock, Search, Star, X } from 'lucide-react';
import { extractErrorMessage, restaurantsApi } from '../api/client';
import { useAppStore } from '../store/useAppStore';
import type { Dish, Restaurant } from '../types';
import { DishCard } from './DishCard';

export function MenuModal({
  restaurant,
  onClose,
}: {
  restaurant: Restaurant;
  onClose: () => void;
}) {
  const { addDishToCart, loadingAction } = useAppStore();
  const [dishes, setDishes] = useState<Dish[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const [maxPrice, setMaxPrice] = useState<string>('');
  const [maxSpice, setMaxSpice] = useState<string>('');

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await restaurantsApi.getMenu(restaurant.restaurant_id, {
          max_price: maxPrice ? Number(maxPrice) : undefined,
          max_spice: maxSpice !== '' ? Number(maxSpice) : undefined,
        });
        if (active) setDishes(res.data.dishes);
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
  }, [restaurant.restaurant_id, maxPrice, maxSpice]);

  const visibleDishes = dishes.filter((d) =>
    d.name.toLowerCase().includes(query.trim().toLowerCase()),
  );

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="flex max-h-[88vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
        <div className="flex items-start justify-between border-b border-slate-200 bg-slate-50 px-6 py-4">
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-lg font-bold text-slate-900">{restaurant.name}</h3>
              <span className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2 py-0.5 text-xs font-bold text-emerald-700">
                <Star className="h-3 w-3 fill-emerald-600 text-emerald-600" />
                {restaurant.rating.toFixed(1)}
              </span>
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              {restaurant.cuisine} • {restaurant.city}
              {restaurant.estimated_eta_minutes !== undefined && (
                <span className="inline-flex items-center gap-1 ml-2">
                  <Clock className="h-3 w-3" /> {restaurant.estimated_eta_minutes} mins
                </span>
              )}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 px-6 py-3 bg-white">
          <div className="relative flex-1 min-w-[180px]">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter dishes..."
              className="w-full rounded-xl border border-slate-200 py-1.5 pl-9 pr-3 text-xs focus:border-orange-500 focus:outline-none"
            />
          </div>
          <select
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            className="rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
          >
            <option value="">Any price</option>
            <option value="200">Under ₹200</option>
            <option value="300">Under ₹300</option>
            <option value="450">Under ₹450</option>
          </select>
          <select
            value={maxSpice}
            onChange={(e) => setMaxSpice(e.target.value)}
            className="rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
          >
            <option value="">Any spice</option>
            <option value="1">Mild (≤1)</option>
            <option value="2">Medium (≤2)</option>
            <option value="3">Spicy (≤3)</option>
          </select>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          {error && (
            <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
              {error}
            </div>
          )}

          {loading ? (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {[1, 2, 3, 4].map((i) => (
                <div key={i} className="h-28 rounded-2xl bg-slate-100 animate-pulse" />
              ))}
            </div>
          ) : visibleDishes.length === 0 ? (
            <p className="py-12 text-center text-sm text-slate-500">
              No safe dishes match these filters for your dietary/allergen profile.
            </p>
          ) : (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {visibleDishes.map((dish) => (
                <DishCard
                  key={dish.dish_id}
                  dish={dish}
                  adding={loadingAction}
                  onAdd={(d) => addDishToCart(d.dish_id, 1)}
                />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
