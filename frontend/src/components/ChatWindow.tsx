import { useEffect, useRef } from 'react';
import { Loader2, Sparkles } from 'lucide-react';
import type { ChatMessageItem } from '../types';
import { ChatMessage } from './ChatMessage';

const SUGGESTIONS = [
  'Order something spicy and vegetarian under ₹300 that arrives in 30 mins',
  'Show me top-rated South Indian restaurants nearby',
  'Get me a light Jain lunch',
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
    <div className="flex-1 overflow-y-auto p-4 space-y-4">
      {messages.length === 0 ? (
        <div className="flex h-full flex-col items-center justify-center text-center px-4 py-12">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-orange-100 text-orange-600">
            <Sparkles className="h-6 w-6" />
          </div>
          <h2 className="mt-4 text-lg font-semibold text-slate-900">
            What are you craving today?
          </h2>
          <p className="mt-1 max-w-md text-sm text-slate-500">
            Tell Genie your budget, spice preference, or delivery time. Your dietary and allergen
            guardrails are enforced automatically.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => onSuggestionClick(s)}
                className="rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-700 hover:border-orange-300 hover:bg-orange-50 transition"
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      ) : (
        messages.map((m) => <ChatMessage key={m.id} message={m} />)
      )}

      {loading && (
        <div className="flex items-center gap-2 text-xs text-slate-500 pl-11">
          <Loader2 className="h-4 w-4 animate-spin text-orange-500" />
          <span>Genie is thinking and checking live menus...</span>
        </div>
      )}
      <div ref={bottomRef} />
    </div>
  );
}
