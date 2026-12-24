import { create } from 'zustand';
import { authApi, cartApi, chatApi, extractErrorMessage, ordersApi } from '../api/client';
import type {
  Cart,
  ChatMessageItem,
  Dish,
  Order,
  OrderPreview,
  Restaurant,
  ToolCallTraceItem,
  UserProfile,
} from '../types';

interface AppState {
  token: string | null;
  user: UserProfile | null;
  cart: Cart | null;
  activePreview: OrderPreview | null;
  conversationId: string | null;
  messages: ChatMessageItem[];
  orders: Order[];
  loadingChat: boolean;
  loadingAction: boolean;
  error: string | null;

  setAuth: (token: string, user: UserProfile) => void;
  logout: () => void;
  clearError: () => void;
  loadSession: () => Promise<void>;
  refreshCart: () => Promise<void>;
  sendMessage: (text: string) => Promise<void>;
  updateCartQuantity: (dishId: string, quantity: number) => Promise<void>;
  clearCart: () => Promise<void>;
  requestPreview: () => Promise<void>;
  confirmOrder: (reconfirmedAbove2000?: boolean) => Promise<Order | null>;
  rejectPreview: () => void;
  fetchOrders: () => Promise<void>;
  newConversation: () => void;
  updateProfile: (payload: Partial<Pick<UserProfile, 'name' | 'city' | 'address' | 'diet' | 'allergens' | 'default_budget'>>) => Promise<boolean>;
}

function extractCardsFromToolCalls(toolCalls: ToolCallTraceItem[]): {
  restaurants: Restaurant[];
  dishes: Dish[];
} {
  const restaurants: Restaurant[] = [];
  const dishes: Dish[] = [];
  for (const tc of toolCalls) {
    if (!tc.ok || !tc.result) continue;
    const data = (tc.result as { data?: Record<string, unknown> }).data;
    if (!data) continue;
    if (tc.name === 'search_restaurants' && Array.isArray(data.restaurants)) {
      restaurants.push(...(data.restaurants as Restaurant[]).slice(0, 4));
    }
    if (tc.name === 'get_menu' && Array.isArray(data.dishes)) {
      dishes.push(...(data.dishes as Dish[]).slice(0, 6));
    }
  }
  return { restaurants, dishes };
}

export const useAppStore = create<AppState>((set, get) => ({
  token: localStorage.getItem('tg_token'),
  user: null,
  cart: null,
  activePreview: null,
  conversationId: localStorage.getItem('tg_conversation_id'),
  messages: [],
  orders: [],
  loadingChat: false,
  loadingAction: false,
  error: null,

  setAuth: (token, user) => {
    localStorage.setItem('tg_token', token);
    set({ token, user, error: null });
  },

  logout: () => {
    localStorage.removeItem('tg_token');
    localStorage.removeItem('tg_conversation_id');
    set({
      token: null,
      user: null,
      cart: null,
      activePreview: null,
      conversationId: null,
      messages: [],
      orders: [],
      error: null,
    });
  },

  clearError: () => set({ error: null }),

  loadSession: async () => {
    const token = get().token;
    if (!token) return;
    try {
      const [meRes, cartRes] = await Promise.all([authApi.me(), cartApi.get()]);
      set({ user: meRes.data.user, cart: cartRes.data.cart });

      const savedConvId = localStorage.getItem('tg_conversation_id');
      if (savedConvId) {
        try {
          const convRes = await chatApi.getConversation(savedConvId);
          const conv = convRes.data.conversation;
          const hydrated: ChatMessageItem[] = conv.messages
            .filter((m) => (m.role === 'user' || m.role === 'assistant') && m.content)
            .map((m, idx) => ({
              id: `hist-${idx}`,
              role: m.role as 'user' | 'assistant',
              content: m.content || '',
              timestamp: new Date().toISOString(),
            }));
          set({
            conversationId: conv.conversation_id,
            messages: hydrated,
            activePreview: conv.active_preview,
          });
        } catch {
          localStorage.removeItem('tg_conversation_id');
          set({ conversationId: null });
        }
      }
    } catch {
      get().logout();
    }
  },

  refreshCart: async () => {
    try {
      const res = await cartApi.get();
      set({ cart: res.data.cart });
    } catch (err) {
      set({ error: extractErrorMessage(err) });
    }
  },

  sendMessage: async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    const userMsg: ChatMessageItem = {
      id: `u-${Date.now()}`,
      role: 'user',
      content: trimmed,
      timestamp: new Date().toISOString(),
    };
    set((s) => ({
      messages: [...s.messages, userMsg],
      loadingChat: true,
      error: null,
    }));

    try {
      const res = await chatApi.send(trimmed, get().conversationId);
      const { conversation_id, reply, tool_calls, cart, active_preview } = res.data;
      const { restaurants, dishes } = extractCardsFromToolCalls(tool_calls || []);
      const botMsg: ChatMessageItem = {
        id: `a-${Date.now()}`,
        role: 'assistant',
        content: reply,
        tool_calls,
        restaurants,
        dishes,
        timestamp: new Date().toISOString(),
      };
      localStorage.setItem('tg_conversation_id', conversation_id);
      set((s) => ({
        conversationId: conversation_id,
        messages: [...s.messages, botMsg],
        cart,
        activePreview: active_preview,
        loadingChat: false,
      }));
    } catch (err) {
      set({ loadingChat: false, error: extractErrorMessage(err) });
    }
  },

  updateCartQuantity: async (dishId: string, quantity: number) => {
    set({ loadingAction: true, error: null });
    try {
      const res = await cartApi.updateItem(dishId, quantity);
      set({ cart: res.data.cart, activePreview: null, loadingAction: false });
    } catch (err) {
      set({ loadingAction: false, error: extractErrorMessage(err) });
    }
  },

  clearCart: async () => {
    set({ loadingAction: true, error: null });
    try {
      const res = await cartApi.clear();
      set({ cart: res.data.cart, activePreview: null, loadingAction: false });
    } catch (err) {
      set({ loadingAction: false, error: extractErrorMessage(err) });
    }
  },

  requestPreview: async () => {
    set({ loadingAction: true, error: null });
    try {
      const res = await ordersApi.preview(false);
      set({ activePreview: res.data.preview, loadingAction: false });
    } catch (err) {
      set({ loadingAction: false, error: extractErrorMessage(err) });
    }
  },

  confirmOrder: async (reconfirmedAbove2000 = false) => {
    const preview = get().activePreview;
    if (!preview) return null;
    set({ loadingAction: true, error: null });
    try {
      const res = await ordersApi.place(preview.confirmation_id, reconfirmedAbove2000);
      const order = res.data.order;
      set((s) => ({
        activePreview: null,
        loadingAction: false,
        orders: [order, ...s.orders],
        messages: [
          ...s.messages,
          {
            id: `sys-${Date.now()}`,
            role: 'assistant',
            content: `Order ${order.order_id} placed successfully! Status: ${order.status} (ETA: ${order.eta} mins).`,
            timestamp: new Date().toISOString(),
          },
        ],
      }));
      await get().refreshCart();
      return order;
    } catch (err) {
      set({ loadingAction: false, error: extractErrorMessage(err) });
      return null;
    }
  },

  rejectPreview: () => {
    set({ activePreview: null });
  },

  fetchOrders: async () => {
    set({ loadingAction: true, error: null });
    try {
      const res = await ordersApi.list();
      set({ orders: res.data.orders, loadingAction: false });
    } catch (err) {
      set({ loadingAction: false, error: extractErrorMessage(err) });
    }
  },

  newConversation: () => {
    localStorage.removeItem('tg_conversation_id');
    set({ conversationId: null, messages: [], activePreview: null, error: null });
  },

  updateProfile: async (payload) => {
    set({ loadingAction: true, error: null });
    try {
      const res = await authApi.updateMe(payload);
      set({ user: res.data.user, loadingAction: false });
      await get().refreshCart();
      return true;
    } catch (err) {
      set({ loadingAction: false, error: extractErrorMessage(err) });
      return false;
    }
  },
}));
