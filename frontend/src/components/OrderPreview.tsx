import { AlertTriangle, Clock, MapPin } from 'lucide-react';
import type { OrderPreview as OrderPreviewType } from '../types';

export function OrderPreview({
  preview,
  onConfirmClick,
  onCancelClick,
}: {
  preview: OrderPreviewType;
  onConfirmClick: () => void;
  onCancelClick: () => void;
}) {
  return (
    <div className="rounded-xl border-2 border-orange-200 bg-orange-50/50 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-bold text-slate-900">Order Preview</h3>
        <span className="font-mono text-[11px] text-slate-500">{preview.confirmation_id}</span>
      </div>

      <div className="text-xs text-slate-700 space-y-1">
        <p className="font-semibold text-slate-900">{preview.restaurant_name}</p>
        <p className="flex items-center gap-1">
          <MapPin className="h-3.5 w-3.5 text-slate-500" />
          {preview.delivery_address}
        </p>
        <p className="flex items-center gap-1">
          <Clock className="h-3.5 w-3.5 text-slate-500" />
          Estimated Delivery: {preview.eta_minutes} mins
        </p>
      </div>

      {preview.requires_reconfirmation && (
        <div className="flex items-start gap-2 rounded-lg bg-amber-100 p-2.5 text-xs text-amber-900">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" />
          <span>Order total exceeds ₹2,000. Explicit confirmation is required.</span>
        </div>
      )}

      <div className="flex justify-between border-t border-orange-200 pt-2 text-sm font-bold text-slate-900">
        <span>Total Payable</span>
        <span>₹{preview.total.toFixed(2)}</span>
      </div>

      <div className="flex gap-2">
        <button
          type="button"
          onClick={onCancelClick}
          className="flex-1 rounded-lg border border-slate-300 bg-white py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          Dismiss
        </button>
        <button
          type="button"
          onClick={onConfirmClick}
          className="flex-1 rounded-lg bg-orange-500 py-2 text-xs font-semibold text-white hover:bg-orange-600"
        >
          Confirm & Place
        </button>
      </div>
    </div>
  );
}
