import { Minus, Plus, ShoppingBag, Trash2 } from 'lucide-react';
import type { Cart } from '../types';

export function CartPanel({
  cart,
  loading,
  onUpdateQty,
  onClear,
  onPreviewOrder,
}: {
  cart: Cart | null;
  loading: boolean;
  onUpdateQty: (dishId: string, qty: number) => void;
  onClear: () => void;
  onPreviewOrder: () => void;
}) {
  const isEmpty = !cart || cart.items.length === 0;

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
      <div className="flex items-center justify-between border-b border-slate-100 pb-3">
        <div className="flex items-center gap-2">
          <ShoppingBag className="h-4 w-4 text-orange-500" />
          <h3 className="font-semibold text-slate-900">Your Cart</h3>
        </div>
        {!isEmpty && (
          <button
            type="button"
            disabled={loading}
            onClick={onClear}
            className="inline-flex items-center gap-1 text-xs text-rose-600 hover:text-rose-700 disabled:opacity-50"
          >
            <Trash2 className="h-3.5 w-3.5" /> Clear
          </button>
        )}
      </div>

      {isEmpty ? (
        <p className="py-6 text-center text-sm text-slate-500">
          Your cart is empty. Ask Genie to add dishes!
        </p>
      ) : (
        <div className="mt-3 space-y-3">
          {cart.restaurant_name && (
            <div className="text-xs font-medium text-slate-600">
              From <span className="text-slate-900">{cart.restaurant_name}</span>
              {cart.eta_minutes !== null && ` • Est. ${cart.eta_minutes} mins`}
            </div>
          )}

          <div className="divide-y divide-slate-100">
            {cart.items.map((item) => (
              <div key={item.dish_id} className="flex items-center justify-between gap-2 py-2">
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-slate-800">{item.name}</p>
                  <p className="text-xs text-slate-500">₹{item.price} each</p>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => onUpdateQty(item.dish_id, item.quantity - 1)}
                    className="rounded border border-slate-200 p-1 hover:bg-slate-100 disabled:opacity-50"
                  >
                    <Minus className="h-3 w-3" />
                  </button>
                  <span className="w-5 text-center text-xs font-semibold">{item.quantity}</span>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => onUpdateQty(item.dish_id, item.quantity + 1)}
                    className="rounded border border-slate-200 p-1 hover:bg-slate-100 disabled:opacity-50"
                  >
                    <Plus className="h-3 w-3" />
                  </button>
                </div>
                <span className="w-14 text-right text-sm font-semibold text-slate-900">
                  ₹{item.line_total}
                </span>
              </div>
            ))}
          </div>

          <div className="space-y-1 border-t border-slate-100 pt-3 text-xs text-slate-600">
            <div className="flex justify-between">
              <span>Subtotal</span>
              <span>₹{cart.subtotal.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span>Delivery Fee</span>
              <span>₹{cart.delivery_fee.toFixed(2)}</span>
            </div>
            <div className="flex justify-between pt-1 text-sm font-bold text-slate-900">
              <span>Total</span>
              <span>₹{cart.total.toFixed(2)}</span>
            </div>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={onPreviewOrder}
            className="w-full rounded-xl bg-slate-900 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50 transition"
          >
            Preview Order
          </button>
        </div>
      )}
    </div>
  );
}
