import { ChevronRight, Clock, MapPin, Star } from 'lucide-react';
import type { Restaurant } from '../types';

export function RestaurantCard({
  restaurant,
  onSelect,
}: {
  restaurant: Restaurant;
  onSelect?: (restaurant: Restaurant) => void;
}) {
  return (
    <div
      onClick={() => onSelect?.(restaurant)}
      role={onSelect ? 'button' : undefined}
      tabIndex={onSelect ? 0 : undefined}
      onKeyDown={(e) => {
        if (onSelect && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault();
          onSelect(restaurant);
        }
      }}
      className={`group rounded-2xl border border-slate-200 bg-white p-4 shadow-xs transition ${
        onSelect
          ? 'cursor-pointer hover:border-orange-300 hover:shadow-md'
          : ''
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <h4 className="truncate font-semibold text-slate-900 group-hover:text-orange-600 transition">
            {restaurant.name}
          </h4>
          <span className="mt-1 inline-block rounded-full bg-orange-50 px-2.5 py-0.5 text-[11px] font-medium text-orange-700">
            {restaurant.cuisine}
          </span>
        </div>
        <span className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-emerald-50 px-2 py-1 text-xs font-bold text-emerald-700">
          <Star className="h-3.5 w-3.5 fill-emerald-600 text-emerald-600" />
          {restaurant.rating.toFixed(1)}
        </span>
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5 text-xs text-slate-600">
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5 text-slate-400" />
            {restaurant.city}
          </span>
          {restaurant.estimated_eta_minutes !== undefined && (
            <span className="inline-flex items-center gap-1 font-medium text-slate-800">
              <Clock className="h-3.5 w-3.5 text-orange-500" />
              {restaurant.estimated_eta_minutes}m
            </span>
          )}
          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-700">
            {'₹'.repeat(restaurant.price_band)}
          </span>
        </div>
        {onSelect && (
          <span className="inline-flex items-center gap-0.5 text-xs font-semibold text-orange-600">
            Menu <ChevronRight className="h-3.5 w-3.5" />
          </span>
        )}
      </div>
    </div>
  );
}
