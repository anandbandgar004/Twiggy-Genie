import axios from 'axios';
import type { Cart, Dish, Order, OrderPreview, Restaurant, ToolCallTraceItem, UserProfile } from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

export const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('tg_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function extractErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { error?: string; detail?: string } | undefined;
    return data?.error || data?.detail || err.message;
  }
  return err instanceof Error ? err.message : 'An unexpected error occurred.';
}

export function extractErrorCode(err: unknown): string | undefined {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { code?: string } | undefined;
    return data?.code;
  }
  return undefined;
}

export const authApi = {
  register: (payload: {
    name: string;
    email: string;
    password: string;
    city: string;
    address: string;
    diet: string;
    allergens: string[];
    default_budget: number;
  }) => api.post<{ token: string; user: UserProfile }>('/api/auth/register', payload),

  login: (payload: { email: string; password: string }) =>
    api.post<{ token: string; user: UserProfile }>('/api/auth/login', payload),

  me: () => api.get<{ user: UserProfile }>('/api/auth/me'),

  updateMe: (payload: Partial<Pick<UserProfile, 'name' | 'city' | 'address' | 'diet' | 'allergens' | 'default_budget'>>) =>
    api.patch<{ user: UserProfile }>('/api/auth/me', payload),
};

export const cartApi = {
  get: () => api.get<{ cart: Cart }>('/api/cart/'),
  addItem: (dish_id: string, quantity = 1, replace_restaurant = false) =>
    api.post<{ cart: Cart }>('/api/cart/items/', { dish_id, quantity, replace_restaurant }),
  updateItem: (dish_id: string, quantity: number) =>
    api.patch<{ cart: Cart }>(`/api/cart/items/${dish_id}/`, { quantity }),
  removeItem: (dish_id: string) => api.delete<{ cart: Cart }>(`/api/cart/items/${dish_id}/`),
  clear: () => api.delete<{ cart: Cart }>('/api/cart/'),
};

export const ordersApi = {
  preview: (ignore_default_budget = false) =>
    api.post<{ preview: OrderPreview }>('/api/orders/preview/', { ignore_default_budget }),
  place: (confirmation_id: string, reconfirmed_above_2000 = false) =>
    api.post<{ order: Order }>('/api/orders/', { confirmation_id, reconfirmed_above_2000 }),
  list: () => api.get<{ orders: Order[] }>('/api/orders/'),
  get: (order_id: string) => api.get<{ order: Order }>(`/api/orders/${order_id}/`),
  cancel: (order_id: string) => api.post<{ order: Order }>(`/api/orders/${order_id}/cancel/`),
};

export const restaurantsApi = {
  search: (params?: {
    city?: string;
    cuisine?: string;
    min_rating?: number;
    price_band?: number;
    max_eta?: number;
    q?: string;
  }) => api.get<{ restaurants: Restaurant[]; count: number }>('/api/restaurants/', { params }),

  getMenu: (
    restaurantId: string,
    params?: {
      max_price?: number;
      max_spice?: number;
      jain_only?: boolean;
    },
  ) =>
    api.get<{ restaurant: Restaurant; dishes: Dish[]; total_dishes: number }>(
      `/api/restaurants/${restaurantId}/menu/`,
      { params },
    ),
};

export const chatApi = {
  list: () =>
    api.get<{
      conversations: Array<{
        conversation_id: string;
        updated_at: string;
        messages: Array<{ role: string; content?: string }>;
      }>;
    }>('/api/chat/'),
  getConversation: (conversation_id: string) =>
    api.get<{
      conversation: {
        conversation_id: string;
        messages: Array<{ role: string; content?: string }>;
        active_preview: OrderPreview | null;
      };
    }>(`/api/chat/${conversation_id}/`),

  send: (message: string, conversation_id?: string | null) =>
    api.post<{
      conversation_id: string;
      reply: string;
      tool_calls: ToolCallTraceItem[];
      cart: Cart;
      active_preview: OrderPreview | null;
      order: Order | null;
      latency_ms: number;
    }>('/api/chat/', { message, conversation_id }),
};
