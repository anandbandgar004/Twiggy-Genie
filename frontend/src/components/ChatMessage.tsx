import { Bot, User } from 'lucide-react';
import type { ChatMessageItem } from '../types';
import { DishCard } from './DishCard';
import { RestaurantCard } from './RestaurantCard';
import { ToolCallTrace } from './ToolCallTrace';

export function ChatMessage({ message }: { message: ChatMessageItem }) {
  const isUser = message.role === 'user';

  return (
    <div className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-orange-100 text-orange-600">
          <Bot className="h-4 w-4" />
        </div>
      )}

      <div className={`max-w-[85%] space-y-2 ${isUser ? 'items-end' : 'items-start'}`}>
        <div
          className={`rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap ${
            isUser
              ? 'bg-orange-500 text-white rounded-br-xs'
              : 'bg-white border border-slate-200 text-slate-800 rounded-bl-xs shadow-xs'
          }`}
        >
          {message.content}
        </div>

        {!isUser && message.restaurants && message.restaurants.length > 0 && (
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {message.restaurants.map((r) => (
              <RestaurantCard key={r.restaurant_id} restaurant={r} />
            ))}
          </div>
        )}

        {!isUser && message.dishes && message.dishes.length > 0 && (
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {message.dishes.map((d) => (
              <DishCard key={d.dish_id} dish={d} />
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
