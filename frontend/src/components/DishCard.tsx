import { Flame, Leaf, Plus, Star } from 'lucide-react';
import type { Dish } from '../types';

export function DishCard({
  dish,
  onAdd,
  adding,
}: {
  dish: Dish;
  onAdd?: (dish: Dish) => void;
  adding?: boolean;
}) {
  const vegColor =
    dish.veg_type === 'veg'
      ? 'border-emerald-600 text-emerald-700'
      : dish.veg_type === 'egg'
        ? 'border-amber-500 text-amber-700'
        : 'border-rose-600 text-rose-700';

  const dotColor =
    dish.veg_type === 'veg'
      ? 'bg-emerald-600'
      : dish.veg_type === 'egg'
        ? 'bg-amber-500'
        : 'bg-rose-600';

  return (
    <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-3.5 shadow-xs hover:border-orange-200 transition">
      <div>
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <span
              className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-xs border-2 ${vegColor}`}
              title={dish.veg_type}
            >
              <span className={`h-1.5 w-1.5 rounded-full ${dotColor}`} />
            </span>
            <h4 className="truncate text-sm font-semibold text-slate-900">{dish.name}</h4>
          </div>
          <span className="shrink-0 text-sm font-bold text-slate-900">₹{dish.price}</span>
        </div>

        <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
          {dish.jain_friendly && (
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 font-medium text-emerald-700">
              <Leaf className="h-3 w-3" /> Jain
            </span>
          )}
          <span className="inline-flex items-center gap-0.5 text-amber-600 font-medium">
            <Star className="h-3 w-3 fill-amber-500 text-amber-500" />
            {dish.rating.toFixed(1)}
          </span>
          <span className="inline-flex items-center gap-0.5" title={`Spice ${dish.spice_level}/5`}>
            <Flame className="h-3 w-3 text-orange-500" />
            {dish.spice_level}/5
          </span>
          <span>• {dish.prep_minutes}m prep</span>
        </div>

        {dish.allergens.length > 0 && (
          <div className="mt-1.5 flex flex-wrap gap-1">
            {dish.allergens.map((a) => (
              <span
                key={a}
                className="rounded bg-rose-50 px-1.5 py-0.5 text-[10px] font-medium text-rose-700"
              >
                {a}
              </span>
            ))}
          </div>
        )}
      </div>

      {onAdd && (
        <button
          type="button"
          disabled={adding}
          onClick={() => onAdd(dish)}
          className="mt-3 inline-flex w-full items-center justify-center gap-1 rounded-xl border border-orange-200 bg-orange-50 py-1.5 text-xs font-semibold text-orange-700 hover:bg-orange-500 hover:text-white disabled:opacity-50 transition"
        >
          <Plus className="h-3.5 w-3.5" /> Add to Cart
        </button>
      )}
    </div>
  );
}
