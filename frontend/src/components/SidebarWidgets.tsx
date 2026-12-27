import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Clock, MapPin, ShieldCheck, Sparkles, Star, Utensils } from 'lucide-react';
import { restaurantsApi } from '../api/client';
import { useAppStore } from '../store/useAppStore';
import type { Restaurant } from '../types';

export function SidebarWidgets() {
  const { user, orders, setSelectedRestaurant } = useAppStore();
  const [topRestaurants, setTopRestaurants] = useState<Restaurant[]>([]);

  useEffect(() => {
    let active = true;
    restaurantsApi
      .search({ min_rating: 4.2 })
      .then((res) => {
        if (active) setTopRestaurants(res.data.restaurants.slice(0, 3));
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [user?.city, user?.diet, user?.allergens]);

  if (!user) return null;

  return (
    <div className="space-y-4">
      {/* Safety & Delivery Profile Summary */}
      <div className="rounded-2xl border border-emerald-200/80 bg-gradient-to-br from-emerald-50/80 to-white p-4 shadow-xs">
        <div className="flex items-center gap-2 text-emerald-800">
          <ShieldCheck className="h-4 w-4 text-emerald-600" />
          <h4 className="text-xs font-bold uppercase tracking-wider">Active Safety Guardrails</h4>
        </div>
        <div className="mt-2.5 space-y-1.5 text-xs text-slate-700">
          <p className="flex items-center gap-1.5">
            <MapPin className="h-3.5 w-3.5 text-slate-400 shrink-0" />
            <span className="truncate">{user.address || `${user.city} Central`}</span>
          </p>
          <div className="flex flex-wrap gap-1.5 pt-1">
            <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800 capitalize">
              Diet: {user.diet}
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
              Budget: ₹{user.default_budget}
            </span>
            {user.allergens.map((a) => (
              <span
                key={a}
                className="rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-semibold text-rose-700"
              >
                No {a}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Top Picks Nearby */}
      {topRestaurants.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="flex items-center justify-between mb-3">
            <h4 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-700">
              <Sparkles className="h-3.5 w-3.5 text-orange-500" />
              Top Picks in {user.city}
            </h4>
          </div>
          <div className="space-y-2">
            {topRestaurants.map((r) => (
              <button
                key={r.restaurant_id}
                type="button"
                onClick={() => setSelectedRestaurant(r)}
                className="flex w-full items-center justify-between rounded-xl border border-slate-100 bg-slate-50/70 p-2.5 text-left hover:border-orange-200 hover:bg-orange-50/50 transition"
              >
                <div className="min-w-0">
                  <p className="truncate text-xs font-semibold text-slate-900">{r.name}</p>
                  <p className="text-[11px] text-slate-500 flex items-center gap-2 mt-0.5">
                    <span className="inline-flex items-center gap-0.5">
                      <Utensils className="h-3 w-3" /> {r.cuisine}
                    </span>
                    {r.estimated_eta_minutes !== undefined && (
                      <span className="inline-flex items-center gap-0.5">
                        <Clock className="h-3 w-3" /> {r.estimated_eta_minutes}m
                      </span>
                    )}
                  </p>
                </div>
                <span className="ml-2 inline-flex shrink-0 items-center gap-0.5 rounded-md bg-emerald-50 px-1.5 py-0.5 text-[11px] font-bold text-emerald-700">
                  <Star className="h-3 w-3 fill-emerald-600 text-emerald-600" />
                  {r.rating.toFixed(1)}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Recent Orders */}
      {orders.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="flex items-center justify-between mb-2.5">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700">
              Recent Orders
            </h4>
            <Link to="/orders" className="text-[11px] font-semibold text-orange-600 hover:underline">
              View all
            </Link>
          </div>
          <div className="space-y-2">
            {orders.slice(0, 2).map((o) => (
              <Link
                key={o.order_id}
                to={`/orders/${o.order_id}`}
                className="flex items-center justify-between rounded-xl border border-slate-100 p-2.5 text-xs hover:border-orange-200 transition"
              >
                <div className="min-w-0">
                  <p className="truncate font-semibold text-slate-800">
                    {o.restaurant_name || o.restaurant_id}
                  </p>
                  <p className="text-[11px] text-slate-500 font-mono">{o.order_id}</p>
                </div>
                <div className="text-right shrink-0 ml-2">
                  <span className="block font-bold text-slate-900">₹{o.total.toFixed(0)}</span>
                  <span className="text-[10px] font-semibold text-slate-500">
                    {o.status.replace(/_/g, ' ')}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
