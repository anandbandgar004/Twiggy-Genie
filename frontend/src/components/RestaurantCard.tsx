import { Clock, MapPin, Star } from 'lucide-react';
import type { Restaurant } from '../types';

export function RestaurantCard({ restaurant }: { restaurant: Restaurant }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h4 className="font-semibold text-slate-900">{restaurant.name}</h4>
          <p className="text-xs text-slate-500">{restaurant.cuisine}</p>
        </div>
        <span className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-700">
          <Star className="h-3 w-3 fill-emerald-600 text-emerald-600" />
          {restaurant.rating.toFixed(1)}
        </span>
      </div>
      <div className="mt-2.5 flex flex-wrap items-center gap-3 text-xs text-slate-600">
        <span className="inline-flex items-center gap-1">
          <MapPin className="h-3.5 w-3.5 text-slate-400" />
          {restaurant.city}
        </span>
        {restaurant.estimated_eta_minutes !== undefined && (
          <span className="inline-flex items-center gap-1">
            <Clock className="h-3.5 w-3.5 text-slate-400" />
            {restaurant.estimated_eta_minutes} mins
          </span>
        )}
        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px]">
          {'₹'.repeat(restaurant.price_band)}
        </span>
      </div>
    </div>
  );
}
