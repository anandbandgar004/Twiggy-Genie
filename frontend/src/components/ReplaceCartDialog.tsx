import { AlertTriangle } from 'lucide-react';

export function ReplaceCartDialog({
  message,
  onConfirm,
  onCancel,
}: {
  message: string;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-xl space-y-4">
        <div className="flex items-center gap-2.5 text-amber-600">
          <AlertTriangle className="h-5 w-5 shrink-0" />
          <h3 className="text-base font-bold text-slate-900">Replace Current Cart?</h3>
        </div>
        <p className="text-xs leading-relaxed text-slate-600">{message}</p>
        <div className="flex gap-2 pt-1">
          <button
            type="button"
            onClick={onCancel}
            className="flex-1 rounded-xl border border-slate-300 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Keep Existing
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className="flex-1 rounded-xl bg-orange-500 py-2 text-xs font-semibold text-white hover:bg-orange-600"
          >
            Replace Cart
          </button>
        </div>
      </div>
    </div>
  );
}
