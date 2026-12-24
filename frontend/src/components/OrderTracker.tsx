import { CheckCircle2, Circle, XCircle } from 'lucide-react';
import type { Order } from '../types';

const STEPS: Order['status'][] = [
  'PLACED',
  'ACCEPTED',
  'PREPARING',
  'OUT_FOR_DELIVERY',
  'DELIVERED',
];

export function OrderTracker({ status }: { status: Order['status'] }) {
  if (status === 'CANCELLED') {
    return (
      <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm font-semibold text-rose-700">
        <XCircle className="h-5 w-5" />
        <span>This order has been cancelled.</span>
      </div>
    );
  }

  const currentIdx = STEPS.indexOf(status);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-4">
        Live Order Status
      </h4>
      <div className="grid grid-cols-5 gap-2">
        {STEPS.map((step, idx) => {
          const done = idx <= currentIdx;
          return (
            <div key={step} className="flex flex-col items-center text-center gap-1.5">
              {done ? (
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              ) : (
                <Circle className="h-5 w-5 text-slate-300" />
              )}
              <span
                className={`text-[11px] font-medium ${
                  done ? 'text-slate-900' : 'text-slate-400'
                }`}
              >
                {step.replace(/_/g, ' ')}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
