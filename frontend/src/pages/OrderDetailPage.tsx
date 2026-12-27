import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, MapPin, RotateCcw } from 'lucide-react';
import { extractErrorMessage, ordersApi } from '../api/client';
import { Navbar } from '../components/Navbar';
import { OrderTracker } from '../components/OrderTracker';
import { useAppStore } from '../store/useAppStore';
import type { Order } from '../types';

export function OrderDetailPage() {
  const { orderId } = useParams<{ orderId: string }>();
  const [order, setOrder] = useState<Order | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState(false);
  const { reorderFromOrder, loadingAction } = useAppStore();
  const navigate = useNavigate();

  const loadOrder = useCallback(async () => {
    if (!orderId) return;
    try {
      const res = await ordersApi.get(orderId);
      setOrder(res.data.order);
      setError(null);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  }, [orderId]);

  useEffect(() => {
    loadOrder();
    const timer = setInterval(loadOrder, 5000);
    return () => clearInterval(timer);
  }, [loadOrder]);

  const handleCancel = async () => {
    if (!orderId) return;
    setCancelling(true);
    try {
      const res = await ordersApi.cancel(orderId);
      setOrder(res.data.order);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setCancelling(false);
    }
  };

  const canCancel = order && (order.status === 'PLACED' || order.status === 'ACCEPTED');

  return (
    <div className="min-h-screen bg-foodie-pattern">
      <Navbar />
      <main className="mx-auto max-w-3xl p-4 sm:p-6 space-y-4">
        <Link
          to="/orders"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Orders
        </Link>

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            {error}
          </div>
        )}

        {order && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4">
              <div>
                <p className="font-mono text-xs text-slate-500">{order.order_id}</p>
                <h1 className="text-lg font-bold text-slate-900">
                  {order.restaurant_name || order.restaurant_id}
                </h1>
                <p className="mt-1 flex items-center gap-1 text-xs text-slate-600">
                  <MapPin className="h-3.5 w-3.5 text-slate-400" />
                  {order.delivery_address} • ETA {order.eta} mins
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={loadingAction}
                  onClick={async () => {
                    const ok = await reorderFromOrder(order);
                    if (ok) navigate('/');
                  }}
                  className="inline-flex items-center gap-1 rounded-xl border border-orange-200 bg-orange-50 px-3 py-2 text-xs font-semibold text-orange-700 hover:bg-orange-100 disabled:opacity-50"
                >
                  <RotateCcw className="h-3.5 w-3.5" /> Reorder
                </button>
                {canCancel && (
                  <button
                    type="button"
                    disabled={cancelling}
                    onClick={handleCancel}
                    className="rounded-xl border border-rose-300 bg-rose-50 px-4 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                  >
                    {cancelling ? 'Cancelling...' : 'Cancel Order'}
                  </button>
                )}
              </div>
            </div>

            <OrderTracker status={order.status} />

            <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-3">
              <h3 className="text-sm font-bold text-slate-900">Order Summary</h3>
              <div className="divide-y divide-slate-100">
                {order.items_snapshot.map((item) => (
                  <div key={item.dish_id} className="flex justify-between py-2 text-sm">
                    <span className="text-slate-700">
                      {item.quantity}x {item.name}
                    </span>
                    <span className="font-medium text-slate-900">₹{item.line_total.toFixed(2)}</span>
                  </div>
                ))}
              </div>
              <div className="space-y-1 border-t border-slate-200 pt-3 text-xs text-slate-600">
                <div className="flex justify-between">
                  <span>Subtotal</span>
                  <span>₹{order.subtotal.toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Delivery Fee</span>
                  <span>₹{order.delivery_fee.toFixed(2)}</span>
                </div>
                <div className="flex justify-between pt-1 text-sm font-bold text-slate-900">
                  <span>Total</span>
                  <span>₹{order.total.toFixed(2)}</span>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
