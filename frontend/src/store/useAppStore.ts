import { create } from 'zustand';
import {
  authApi,
  cartApi,
  chatApi,
  extractErrorCode,
  extractErrorMessage,
  ordersApi,
} from '../api/client';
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

export interface ConversationSummary {
  conversation_id: string;
  updated_at: string;
  title: string;
}

interface PendingReplace {
  dishId: string;
  quantity: number;
  message: string;
}

interface AppState {
  token: string | null;
  user: UserProfile | null;
  cart: Cart | null;
  activePreview: OrderPreview | null;
  conversationId: string | null;
  conversations: ConversationSummary[];
  messages: ChatMessageItem[];
  orders: Order[];
  pendingReplace: PendingReplace | null;
  selectedRestaurant: Restaurant | null;
  loadingChat: boolean;
  loadingAction: boolean;
  error: string | null;

  setAuth: (token: string, user: UserProfile) => void;
  logout: () => void;
  clearError: () => void;
  setSelectedRestaurant: (r: Restaurant | null) => void;
  dismissPendingReplace: () => void;
  confirmPendingReplace: () => Promise<void>;
  loadSession: () => Promise<void>;
  loadConversations: () => Promise<void>;
  selectConversation: (id: string) => Promise<void>;
  refreshCart: () => Promise<void>;
  addDishToCart: (dishId: string, quantity?: number, replaceRestaurant?: boolean) => Promise<boolean>;
  sendMessage: (text: string) => Promise<void>;
  updateCartQuantity: (dishId: string, quantity: number) => Promise<void>;
  clearCart: () => Promise<void>;
  requestPreview: () => Promise<void>;
  confirmOrder: (reconfirmedAbove2000?: boolean) => Promise<Order | null>;
  rejectPreview: () => void;
  fetchOrders: () => Promise<void>;
  reorderFromOrder: (order: Order) => Promise<boolean>;
  newConversation: () => void;
  updateProfile: (
    payload: Partial<Pick<UserProfile, 'name' | 'city' | 'address' | 'diet' | 'allergens' | 'default_budget'>>,
  ) => Promise<boolean>;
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
  conversations: [],
  messages: [],
  orders: [],
  pendingReplace: null,
  selectedRestaurant: null,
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
      conversations: [],
      messages: [],
      orders: [],
      pendingReplace: null,
      selectedRestaurant: null,
      error: null,
    });
  },

  clearError: () => set({ error: null }),

  setSelectedRestaurant: (r) => set({ selectedRestaurant: r }),

  dismissPendingReplace: () => set({ pendingReplace: null }),

  confirmPendingReplace: async () => {
    const pending = get().pendingReplace;
    if (!pending) return;
    set({ pendingReplace: null });
    await get().addDishToCart(pending.dishId, pending.quantity, true);
  },

  loadSession: async () => {
    const token = get().token;
    if (!token) return;
    try {
      const [meRes, cartRes, ordersRes] = await Promise.all([
        authApi.me(),
        cartApi.get(),
        ordersApi.list(),
      ]);
      set({ user: meRes.data.user, cart: cartRes.data.cart, orders: ordersRes.data.orders });
      await get().loadConversations();

      const savedConvId = localStorage.getItem('tg_conversation_id');
      if (savedConvId) {
        await get().selectConversation(savedConvId);
      }
    } catch {
      get().logout();
    }
  },

  loadConversations: async () => {
    try {
      const res = await chatApi.list();
      const summaries: ConversationSummary[] = res.data.conversations.map((c) => {
        const firstUser = c.messages.find((m) => m.role === 'user' && m.content);
        const title = firstUser?.content
          ? firstUser.content.slice(0, 42) + (firstUser.content.length > 42 ? '...' : '')
          : 'New conversation';
        return {
          conversation_id: c.conversation_id,
          updated_at: c.updated_at,
          title,
        };
      });
      set({ conversations: summaries });
    } catch {
      // Non-fatal
    }
  },

  selectConversation: async (id: string) => {
    try {
      const convRes = await chatApi.getConversation(id);
      const conv = convRes.data.conversation;
      const hydrated: ChatMessageItem[] = conv.messages
        .filter((m) => (m.role === 'user' || m.role === 'assistant') && m.content)
        .map((m, idx) => ({
          id: `hist-${idx}`,
          role: m.role as 'user' | 'assistant',
          content: m.content || '',
          timestamp: new Date().toISOString(),
        }));
      localStorage.setItem('tg_conversation_id', conv.conversation_id);
      set({
        conversationId: conv.conversation_id,
        messages: hydrated,
        activePreview: conv.active_preview,
      });
    } catch {
      localStorage.removeItem('tg_conversation_id');
      set({ conversationId: null, messages: [] });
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

  addDishToCart: async (dishId, quantity = 1, replaceRestaurant = false) => {
    set({ loadingAction: true, error: null });
    try {
      const res = await cartApi.addItem(dishId, quantity, replaceRestaurant);
      set({ cart: res.data.cart, activePreview: null, loadingAction: false });
      return true;
    } catch (err) {
      if (extractErrorCode(err) === 'CROSS_RESTAURANT_CART') {
        set({
          loadingAction: false,
          pendingReplace: {
            dishId,
            quantity,
            message: extractErrorMessage(err),
          },
        });
        return false;
      }
      set({ loadingAction: false, error: extractErrorMessage(err) });
      return false;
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
      await get().loadConversations();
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

  reorderFromOrder: async (order: Order) => {
    set({ loadingAction: true, error: null });
    try {
      await cartApi.clear();
      for (const item of order.items_snapshot) {
        await cartApi.addItem(item.dish_id, item.quantity, true);
      }
      await get().refreshCart();
      set({ loadingAction: false });
      return true;
    } catch (err) {
      set({ loadingAction: false, error: extractErrorMessage(err) });
      return false;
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
