import { useEffect, useRef } from 'react';
import { Sparkles } from 'lucide-react';
import type { ChatMessageItem } from '../types';
import { ChatMessage } from './ChatMessage';

const SUGGESTIONS = [
  'Order something spicy and vegetarian under ₹300 that arrives in 30 mins',
  'Show me top-rated South Indian restaurants nearby',
  'Get me a light Jain lunch',
];

const QUICK_REPLIES = [
  'Show my cart',
  'Preview order',
  'Make it two',
  'Something less spicy',
  'Yes, confirm and place order',
];

export function ChatWindow({
  messages,
  loading,
  onSuggestionClick,
}: {
  messages: ChatMessageItem[];
  loading: boolean;
  onSuggestionClick: (text: string) => void;
}) {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  return (
    <div className="flex-1 overflow-y-auto bg-slate-50/50 p-5 space-y-4">
      {messages.length === 0 ? (
        <div className="flex h-full flex-col items-center justify-center text-center px-4 py-12">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-orange-500 to-amber-500 text-white shadow-md">
            <Sparkles className="h-7 w-7" />
          </div>
          <h2 className="mt-4 text-xl font-bold text-slate-900">
            What are you craving today?
          </h2>
          <p className="mt-1.5 max-w-md text-sm text-slate-500">
            Tell Genie your budget, spice preference, or delivery time—or switch to{' '}
            <span className="font-semibold text-slate-700">Browse Restaurants</span> to explore
            menus visually.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => onSuggestionClick(s)}
                className="rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-medium text-slate-700 shadow-xs hover:border-orange-300 hover:bg-orange-50 transition"
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      ) : (
        <>
          {messages.map((m) => (
            <ChatMessage key={m.id} message={m} />
          ))}

          {!loading && messages[messages.length - 1]?.role === 'assistant' && (
            <div className="flex flex-wrap gap-1.5 pl-11 pt-1">
              {QUICK_REPLIES.map((qr) => (
                <button
                  key={qr}
                  type="button"
                  onClick={() => onSuggestionClick(qr)}
                  className="rounded-full border border-orange-200 bg-orange-50/60 px-3 py-1 text-[11px] font-medium text-orange-700 hover:bg-orange-100 transition"
                >
                  {qr}
                </button>
              ))}
            </div>
          )}
        </>
      )}

      {loading && (
        <div className="flex items-start gap-3 pl-0">
          <div className="h-8 w-8 rounded-full bg-orange-100 animate-pulse" />
          <div className="space-y-2 w-64">
            <div className="h-4 rounded-full bg-slate-200 animate-pulse w-3/4" />
            <div className="h-4 rounded-full bg-slate-200 animate-pulse w-1/2" />
          </div>
        </div>
      )}
      <div ref={bottomRef} />
    </div>
  );
}
