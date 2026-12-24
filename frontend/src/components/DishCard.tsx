import { Flame, Leaf } from 'lucide-react';
import type { Dish } from '../types';

export function DishCard({ dish }: { dish: Dish }) {
  const vegColor =
    dish.veg_type === 'veg'
      ? 'border-emerald-600 text-emerald-700'
      : dish.veg_type === 'egg'
        ? 'border-amber-500 text-amber-700'
        : 'border-rose-600 text-rose-700';

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-3 shadow-xs">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <span
            className={`inline-block h-3.5 w-3.5 rounded-xs border-2 ${vegColor}`}
            title={dish.veg_type}
          />
          <h4 className="text-sm font-semibold text-slate-900">{dish.name}</h4>
        </div>
        <span className="text-sm font-bold text-slate-900">₹{dish.price}</span>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
        {dish.jain_friendly && (
          <span className="inline-flex items-center gap-1 rounded bg-emerald-50 px-1.5 py-0.5 font-medium text-emerald-700">
            <Leaf className="h-3 w-3" /> Jain
          </span>
        )}
        <span className="inline-flex items-center gap-0.5">
          <Flame className="h-3 w-3 text-orange-500" /> Spice {dish.spice_level}/5
        </span>
        <span>• {dish.prep_minutes}m prep</span>
        {dish.allergens.length > 0 && (
          <span className="rounded bg-rose-50 px-1.5 py-0.5 text-rose-700">
            Contains: {dish.allergens.join(', ')}
          </span>
        )}
      </div>
    </div>
  );
}
