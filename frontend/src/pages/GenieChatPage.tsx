import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  History,
  MessageSquare,
  Plus,
  ShoppingBag,
  Store,
  X,
} from 'lucide-react';
import { ActiveOrderBanner } from '../components/ActiveOrderBanner';
import { CartPanel } from '../components/CartPanel';
import { ChatInput } from '../components/ChatInput';
import { ChatWindow } from '../components/ChatWindow';
import { ConfirmationDialog } from '../components/ConfirmationDialog';
import { MenuModal } from '../components/MenuModal';
import { Navbar } from '../components/Navbar';
import { OrderPreview } from '../components/OrderPreview';
import { ReplaceCartDialog } from '../components/ReplaceCartDialog';
import { RestaurantExplorer } from '../components/RestaurantExplorer';
import { SidebarWidgets } from '../components/SidebarWidgets';
import { useAppStore } from '../store/useAppStore';

export function GenieChatPage() {
  const {
    messages,
    cart,
    orders,
    conversations,
    conversationId,
    activePreview,
    selectedRestaurant,
    pendingReplace,
    loadingChat,
    loadingAction,
    error,
    clearError,
    sendMessage,
    updateCartQuantity,
    clearCart,
    requestPreview,
    confirmOrder,
    rejectPreview,
    newConversation,
    selectConversation,
    setSelectedRestaurant,
    dismissPendingReplace,
    confirmPendingReplace,
    fetchOrders,
  } = useAppStore();

  const [tab, setTab] = useState<'chat' | 'browse'>('chat');
  const [historyOpen, setHistoryOpen] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const hasActive = orders.some((o) =>
      ['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY'].includes(o.status),
    );
    if (!hasActive) return;
    const timer = setInterval(() => {
      fetchOrders();
    }, 10000);
    return () => clearInterval(timer);
  }, [orders, fetchOrders]);

  const handleConfirmOrder = async (reconfirmedAbove2000: boolean) => {
    const order = await confirmOrder(reconfirmedAbove2000);
    if (order) {
      setDialogOpen(false);
      navigate(`/orders/${order.order_id}`);
    }
  };

  const cartItemCount = cart?.items.reduce((sum, i) => sum + i.quantity, 0) || 0;

  return (
    <div className="flex min-h-screen flex-col bg-foodie-pattern pb-16 lg:pb-0">
      <Navbar />

      <ActiveOrderBanner orders={orders} />

      {error && (
        <div className="mx-auto mt-3 w-full max-w-7xl px-4">
          <div className="flex items-center justify-between rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
            <span className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              {error}
            </span>
            <button type="button" onClick={clearError}>
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      <main className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-5 p-4 lg:grid-cols-12">
        <section className="relative flex h-[calc(100vh-9.5rem)] flex-col overflow-hidden rounded-2xl border border-slate-200/90 bg-white shadow-sm lg:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-white px-4 py-2.5">
            <div className="flex items-center gap-1 rounded-xl bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => setTab('chat')}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-semibold transition ${
                  tab === 'chat'
                    ? 'bg-white text-orange-600 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <MessageSquare className="h-3.5 w-3.5" /> Genie Chat
              </button>
              <button
                type="button"
                onClick={() => setTab('browse')}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-semibold transition ${
                  tab === 'browse'
                    ? 'bg-white text-orange-600 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Store className="h-3.5 w-3.5" /> Browse Restaurants
              </button>
            </div>

            <div className="flex items-center gap-2">
              {conversations.length > 0 && (
                <button
                  type="button"
                  onClick={() => setHistoryOpen((v) => !v)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50"
                >
                  <History className="h-3.5 w-3.5" />
                  <span>Chats ({conversations.length})</span>
                </button>
              )}
              {messages.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    newConversation();
                    setTab('chat');
                  }}
                  className="inline-flex items-center gap-1 rounded-lg bg-orange-50 px-2.5 py-1 text-xs font-semibold text-orange-600 hover:bg-orange-100"
                >
                  <Plus className="h-3.5 w-3.5" /> New Chat
                </button>
              )}
            </div>
          </div>

          {historyOpen && (
            <div className="border-b border-slate-200 bg-white px-4 py-3 max-h-48 overflow-y-auto space-y-1">
              <div className="flex items-center justify-between mb-1">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Recent Conversations
                </span>
                <button type="button" onClick={() => setHistoryOpen(false)}>
                  <X className="h-3.5 w-3.5 text-slate-400" />
                </button>
              </div>
              {conversations.map((c) => (
                <button
                  key={c.conversation_id}
                  type="button"
                  onClick={() => {
                    selectConversation(c.conversation_id);
                    setHistoryOpen(false);
                    setTab('chat');
                  }}
                  className={`flex w-full items-center justify-between rounded-lg px-3 py-1.5 text-left text-xs transition ${
                    c.conversation_id === conversationId
                      ? 'bg-orange-50 font-semibold text-orange-700'
                      : 'text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  <span className="truncate">{c.title}</span>
                </button>
              ))}
            </div>
          )}

          {tab === 'chat' ? (
            <>
              <ChatWindow
                messages={messages}
                loading={loadingChat}
                onSuggestionClick={(txt) => sendMessage(txt)}
              />
              <ChatInput disabled={loadingChat} onSend={(txt) => sendMessage(txt)} />
            </>
          ) : (
            <RestaurantExplorer />
          )}
        </section>

        <aside id="cart-aside" className="space-y-4 lg:col-span-4">
          <CartPanel
            cart={cart}
            loading={loadingAction}
            onUpdateQty={(dishId, qty) => updateCartQuantity(dishId, qty)}
            onClear={() => clearCart()}
            onPreviewOrder={() => requestPreview()}
          />

          {activePreview && (
            <OrderPreview
              preview={activePreview}
              onConfirmClick={() => setDialogOpen(true)}
              onCancelClick={() => rejectPreview()}
            />
          )}

          <SidebarWidgets />
        </aside>
      </main>

      {cartItemCount > 0 && (
        <div className="fixed bottom-0 inset-x-0 z-30 border-t border-slate-200 bg-white px-4 py-2.5 shadow-lg lg:hidden">
          <a
            href="#cart-aside"
            className="flex items-center justify-between rounded-xl bg-orange-500 px-4 py-2 text-xs font-semibold text-white"
          >
            <span className="inline-flex items-center gap-2">
              <ShoppingBag className="h-4 w-4" />
              {cartItemCount} item{cartItemCount === 1 ? '' : 's'} in cart
            </span>
            <span>₹{cart?.total.toFixed(2)} • View Cart</span>
          </a>
        </div>
      )}

      {selectedRestaurant && (
        <MenuModal
          restaurant={selectedRestaurant}
          onClose={() => setSelectedRestaurant(null)}
        />
      )}

      {pendingReplace && (
        <ReplaceCartDialog
          message={pendingReplace.message}
          onConfirm={confirmPendingReplace}
          onCancel={dismissPendingReplace}
        />
      )}

      {dialogOpen && activePreview && (
        <ConfirmationDialog
          preview={activePreview}
          loading={loadingAction}
          onConfirm={handleConfirmOrder}
          onReject={() => setDialogOpen(false)}
        />
      )}
    </div>
  );
}
