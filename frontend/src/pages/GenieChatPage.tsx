import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, X } from 'lucide-react';
import { CartPanel } from '../components/CartPanel';
import { ChatInput } from '../components/ChatInput';
import { ChatWindow } from '../components/ChatWindow';
import { ConfirmationDialog } from '../components/ConfirmationDialog';
import { Navbar } from '../components/Navbar';
import { OrderPreview } from '../components/OrderPreview';
import { useAppStore } from '../store/useAppStore';

export function GenieChatPage() {
  const {
    messages,
    cart,
    activePreview,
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
  } = useAppStore();

  const [dialogOpen, setDialogOpen] = useState(false);
  const navigate = useNavigate();

  const handleConfirmOrder = async (reconfirmedAbove2000: boolean) => {
    const order = await confirmOrder(reconfirmedAbove2000);
    if (order) {
      setDialogOpen(false);
      navigate(`/orders/${order.order_id}`);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <Navbar />

      {error && (
        <div className="mx-auto mt-3 flex w-full max-w-7xl items-center justify-between rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
          <span className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {error}
          </span>
          <button type="button" onClick={clearError}>
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      <main className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-4 p-4 lg:grid-cols-12">
        <section className="flex h-[calc(100vh-8.5rem)] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-slate-50/40 shadow-xs lg:col-span-8">
          <div className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-2">
            <span className="text-xs font-semibold text-slate-600">Genie Assistant</span>
            {messages.length > 0 && (
              <button
                type="button"
                onClick={newConversation}
                className="text-xs font-medium text-orange-600 hover:underline"
              >
                New Chat
              </button>
            )}
          </div>
          <ChatWindow
            messages={messages}
            loading={loadingChat}
            onSuggestionClick={(txt) => sendMessage(txt)}
          />
          <ChatInput disabled={loadingChat} onSend={(txt) => sendMessage(txt)} />
        </section>

        <aside className="space-y-4 lg:col-span-4">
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
        </aside>
      </main>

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
