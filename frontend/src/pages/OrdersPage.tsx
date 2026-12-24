import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight, Clock, Package } from 'lucide-react';
import { Navbar } from '../components/Navbar';
import { useAppStore } from '../store/useAppStore';

export function OrdersPage() {
  const { orders, loadingAction, fetchOrders } = useAppStore();

  useEffect(() => {
    fetchOrders();
  }, [fetchOrders]);

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <main className="mx-auto max-w-4xl p-4 sm:p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-bold text-slate-900">Order History</h1>
          <button
            type="button"
            onClick={() => fetchOrders()}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Refresh
          </button>
        </div>

        {loadingAction && orders.length === 0 ? (
          <p className="py-12 text-center text-sm text-slate-500">Loading orders...</p>
        ) : orders.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
            <Package className="mx-auto h-8 w-8 text-slate-300" />
            <p className="mt-2 text-sm text-slate-600">You haven&apos;t placed any orders yet.</p>
            <Link
              to="/"
              className="mt-4 inline-block rounded-xl bg-orange-500 px-4 py-2 text-xs font-semibold text-white hover:bg-orange-600"
            >
              Order with Genie
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {orders.map((order) => (
              <Link
                key={order.order_id}
                to={`/orders/${order.order_id}`}
                className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-4 hover:border-orange-300 transition"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-slate-900">
                      {order.order_id}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                      {order.status}
                    </span>
                  </div>
                  <p className="text-sm font-medium text-slate-800">
                    {order.restaurant_name || order.restaurant_id}
                  </p>
                  <p className="flex items-center gap-1 text-xs text-slate-500">
                    <Clock className="h-3.5 w-3.5" /> ETA {order.eta} mins • {order.items_snapshot.length} item(s)
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm font-bold text-slate-900">₹{order.total.toFixed(2)}</span>
                  <ChevronRight className="h-4 w-4 text-slate-400" />
                </div>
              </Link>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
