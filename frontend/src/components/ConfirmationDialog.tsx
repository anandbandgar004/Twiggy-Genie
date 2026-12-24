import { useState } from 'react';
import { AlertTriangle, ShieldCheck } from 'lucide-react';
import type { OrderPreview } from '../types';

export function ConfirmationDialog({
  preview,
  loading,
  onConfirm,
  onReject,
}: {
  preview: OrderPreview;
  loading: boolean;
  onConfirm: (reconfirmedAbove2000: boolean) => void;
  onReject: () => void;
}) {
  const [checkedHighValue, setCheckedHighValue] = useState(false);
  const needsExtraCheck = preview.requires_reconfirmation;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl space-y-4">
        <div className="flex items-center gap-2.5">
          <ShieldCheck className="h-6 w-6 text-orange-500" />
          <h3 className="text-lg font-bold text-slate-900">Confirm Your Order</h3>
        </div>

        <div className="rounded-xl bg-slate-50 p-3.5 text-sm space-y-1.5 border border-slate-200">
          <p className="font-semibold text-slate-900">{preview.restaurant_name}</p>
          <p className="text-xs text-slate-600">Deliver to: {preview.delivery_address}</p>
          <p className="text-xs text-slate-600">ETA: {preview.eta_minutes} mins</p>
          <div className="border-t border-slate-200 pt-2 mt-2 space-y-1">
            {preview.items.map((item) => (
              <div key={item.dish_id} className="flex justify-between text-xs text-slate-700">
                <span>
                  {item.quantity}x {item.name}
                </span>
                <span>₹{item.line_total.toFixed(2)}</span>
              </div>
            ))}
          </div>
          <div className="flex justify-between border-t border-slate-200 pt-2 font-bold text-slate-900">
            <span>Total</span>
            <span>₹{preview.total.toFixed(2)}</span>
          </div>
        </div>

        {needsExtraCheck && (
          <label className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 cursor-pointer">
            <input
              type="checkbox"
              checked={checkedHighValue}
              onChange={(e) => setCheckedHighValue(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              <AlertTriangle className="inline h-3.5 w-3.5 mr-1 text-amber-700" />
              This order exceeds ₹2,000. I explicitly confirm placing this high-value order.
            </span>
          </label>
        )}

        <div className="flex gap-3 pt-1">
          <button
            type="button"
            disabled={loading}
            onClick={onReject}
            className="flex-1 rounded-xl border border-slate-300 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={loading || (needsExtraCheck && !checkedHighValue)}
            onClick={() => onConfirm(needsExtraCheck ? checkedHighValue : false)}
            className="flex-1 rounded-xl bg-orange-500 py-2.5 text-sm font-semibold text-white hover:bg-orange-600 disabled:opacity-50"
          >
            {loading ? 'Placing...' : 'Place Order'}
          </button>
        </div>
      </div>
    </div>
  );
}
