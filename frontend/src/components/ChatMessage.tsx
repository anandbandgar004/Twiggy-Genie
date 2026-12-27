import { Bot, ShieldCheck, User } from 'lucide-react';
import { useAppStore } from '../store/useAppStore';
import type { ChatMessageItem } from '../types';
import { DishCard } from './DishCard';
import { RestaurantCard } from './RestaurantCard';
import { ToolCallTrace } from './ToolCallTrace';

export function ChatMessage({ message }: { message: ChatMessageItem }) {
  const isUser = message.role === 'user';
  const { setSelectedRestaurant, addDishToCart, loadingAction } = useAppStore();

  return (
    <div className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-orange-500 to-amber-500 text-white shadow-xs">
          <Bot className="h-4 w-4" />
        </div>
      )}

      <div className={`max-w-[85%] space-y-2 ${isUser ? 'items-end' : 'items-start'}`}>
        <div
          className={`rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap ${
            isUser
              ? 'bg-orange-500 text-white rounded-br-xs shadow-xs'
              : 'bg-white border border-slate-200 text-slate-800 rounded-bl-xs shadow-xs'
          }`}
        >
          {message.content}
          {!isUser && message.tool_calls && message.tool_calls.length > 0 && (
            <div className="mt-2 inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
              <ShieldCheck className="h-3 w-3" /> Diet &amp; Allergen Guardrails Verified
            </div>
          )}
        </div>

        {!isUser && message.restaurants && message.restaurants.length > 0 && (
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {message.restaurants.map((r) => (
              <RestaurantCard
                key={r.restaurant_id}
                restaurant={r}
                onSelect={(rest) => setSelectedRestaurant(rest)}
              />
            ))}
          </div>
        )}

        {!isUser && message.dishes && message.dishes.length > 0 && (
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {message.dishes.map((d) => (
              <DishCard
                key={d.dish_id}
                dish={d}
                adding={loadingAction}
                onAdd={(dish) => addDishToCart(dish.dish_id, 1)}
              />
            ))}
          </div>
        )}

        {!isUser && message.tool_calls && message.tool_calls.length > 0 && (
          <ToolCallTrace toolCalls={message.tool_calls} />
        )}
      </div>

      {isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700">
          <User className="h-4 w-4" />
        </div>
      )}
    </div>
  );
}
