import { useState } from 'react';
import { CheckCircle2, ChevronDown, ChevronRight, Wrench, XCircle } from 'lucide-react';
import type { ToolCallTraceItem } from '../types';

function summarizeToolCall(tc: ToolCallTraceItem): string {
  const data = (tc.result as { data?: Record<string, unknown> } | undefined)?.data;
  if (!tc.ok) {
    const err = (tc.result as { error?: string } | undefined)?.error;
    return `${tc.name} failed${err ? `: ${err}` : ''}`;
  }
  switch (tc.name) {
    case 'search_restaurants': {
      const count = typeof data?.count === 'number' ? data.count : 0;
      return `Found ${count} matching restaurant${count === 1 ? '' : 's'}`;
    }
    case 'get_menu': {
      const name = (data?.restaurant_name as string) || (tc.args.restaurant_id as string) || '';
      const total = typeof data?.total_dishes === 'number' ? data.total_dishes : 0;
      return `Checked ${name} menu (${total} safe dishes)`;
    }
    case 'add_to_cart':
    case 'update_cart_item': {
      const total = typeof data?.total === 'number' ? `₹${data.total}` : '';
      return `Updated cart ${total ? `(${total})` : ''}`.trim();
    }
    case 'view_cart':
      return 'Checked current cart';
    case 'preview_order': {
      const total = typeof data?.total === 'number' ? `₹${data.total}` : '';
      return `Generated order preview ${total ? `(${total})` : ''}`.trim();
    }
    case 'place_order': {
      const oid = (data?.order_id as string) || '';
      return `Placed order ${oid}`.trim();
    }
    case 'track_order': {
      const status = (data?.status as string) || '';
      return `Tracked order (${status})`;
    }
    case 'cancel_order':
      return 'Cancelled order';
    default:
      return tc.name;
  }
}

export function ToolCallTrace({ toolCalls }: { toolCalls: ToolCallTraceItem[] }) {
  const [open, setOpen] = useState(false);

  if (!toolCalls || toolCalls.length === 0) return null;

  return (
    <div className="mt-2 rounded-xl border border-slate-200 bg-slate-50/80 text-xs">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between px-3 py-2 font-medium text-slate-700 hover:bg-slate-100 rounded-xl"
      >
        <span className="flex items-center gap-1.5">
          <Wrench className="h-3.5 w-3.5 text-orange-500" />
          <span>
            {toolCalls.length} MCP Tool Step{toolCalls.length === 1 ? '' : 's'}
          </span>
        </span>
        {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
      </button>

      {open && (
        <div className="divide-y divide-slate-200 border-t border-slate-200">
          {toolCalls.map((tc, idx) => (
            <div key={`${tc.name}-${idx}`} className="p-2.5 space-y-1">
              <div className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 font-medium text-slate-800">
                  {tc.ok ? (
                    <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  ) : (
                    <XCircle className="h-3.5 w-3.5 shrink-0 text-rose-600" />
                  )}
                  {summarizeToolCall(tc)}
                </span>
                <span className="shrink-0 font-mono text-[10px] text-slate-500">
                  {tc.duration_ms} ms
                </span>
              </div>
              <pre className="overflow-x-auto rounded bg-white p-1.5 text-[11px] text-slate-600 border border-slate-100">
                {tc.name}({JSON.stringify(tc.args)})
              </pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
