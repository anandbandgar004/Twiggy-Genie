export type DietType = 'veg' | 'nonveg' | 'Jain' | 'eggetarian';

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  city: string;
  address: string;
  delivery_coordinates: { lat: number; lng: number };
  diet: DietType;
  allergens: string[];
  default_budget: number;
  is_eval: boolean;
}

export interface Restaurant {
  restaurant_id: string;
  name: string;
  city: string;
  cuisine: string;
  description: string;
  rating: number;
  open_hours: string;
  is_open: boolean;
  price_band: number;
  estimated_eta_minutes?: number;
  matching_dish_count?: number;
}

export interface Dish {
  dish_id: string;
  restaurant_id: string;
  name: string;
  veg_type: 'veg' | 'egg' | 'nonveg';
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  price: number;
  prep_minutes: number;
  rating: number;
}

export interface CartItem {
  dish_id: string;
  name: string;
  veg_type: string;
  jain_friendly: boolean;
  price: number;
  quantity: number;
  line_total: number;
}

export interface Cart {
  user_id: string;
  restaurant_id: string | null;
  restaurant_name: string | null;
  items: CartItem[];
  subtotal: number;
  delivery_fee: number;
  total: number;
  eta_minutes: number | null;
}

export interface OrderPreview {
  confirmation_id: string;
  restaurant_id: string;
  restaurant_name: string;
  items: CartItem[];
  subtotal: number;
  delivery_fee: number;
  total: number;
  eta_minutes: number;
  delivery_address: string;
  requires_reconfirmation: boolean;
  expires_at: string;
}

export interface Order {
  order_id: string;
  user_id: string;
  restaurant_id: string;
  restaurant_name?: string;
  items_snapshot: CartItem[];
  subtotal: number;
  delivery_fee: number;
  total: number;
  delivery_address: string;
  eta: number;
  status: 'PLACED' | 'ACCEPTED' | 'PREPARING' | 'OUT_FOR_DELIVERY' | 'DELIVERED' | 'CANCELLED';
  created_at: string;
  updated_at: string;
}

export interface ToolCallTraceItem {
  name: string;
  args: Record<string, unknown>;
  ok: boolean;
  result: Record<string, unknown>;
  duration_ms: number;
}

export interface ChatMessageItem {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  tool_calls?: ToolCallTraceItem[];
  restaurants?: Restaurant[];
  dishes?: Dish[];
  timestamp: string;
}
