import { ArrowRight, Package } from 'lucide-react';
import { Link } from 'react-router-dom';
import type { Order } from '../types';

const ACTIVE_STATUSES = new Set(['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY']);

export function ActiveOrderBanner({ orders }: { orders: Order[] }) {
  const active = orders.find((o) => ACTIVE_STATUSES.has(o.status));
  if (!active) return null;

  return (
    <div className="mx-auto mt-3 w-full max-w-7xl px-4">
      <Link
        to={`/orders/${active.order_id}`}
        className="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-900 hover:bg-emerald-100 transition"
      >
        <div className="flex items-center gap-2.5">
          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-emerald-600 text-white">
            <Package className="h-3.5 w-3.5" />
          </span>
          <span>
            <strong className="font-semibold">Active Order {active.order_id}</strong> •{' '}
            {active.restaurant_name || active.restaurant_id} •{' '}
            <span className="rounded-full bg-white px-2 py-0.5 font-semibold text-emerald-700">
              {active.status.replace(/_/g, ' ')}
            </span>{' '}
            • ETA {active.eta} mins
          </span>
        </div>
        <span className="inline-flex items-center gap-1 font-semibold text-emerald-800">
          Track <ArrowRight className="h-3.5 w-3.5" />
        </span>
      </Link>
    </div>
  );
}
