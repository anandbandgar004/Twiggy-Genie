import { useState } from 'react';
import { CheckCircle2, ChevronDown, ChevronRight, Wrench, XCircle } from 'lucide-react';
import type { ToolCallTraceItem } from '../types';

export function ToolCallTrace({ toolCalls }: { toolCalls: ToolCallTraceItem[] }) {
  const [open, setOpen] = useState(false);

  if (!toolCalls || toolCalls.length === 0) return null;

  return (
    <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50 text-xs">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between px-3 py-2 font-medium text-slate-700 hover:bg-slate-100 rounded-lg"
      >
        <span className="flex items-center gap-1.5">
          <Wrench className="h-3.5 w-3.5 text-slate-500" />
          Tool Calls ({toolCalls.length})
        </span>
        {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
      </button>

      {open && (
        <div className="divide-y divide-slate-200 border-t border-slate-200">
          {toolCalls.map((tc, idx) => (
            <div key={`${tc.name}-${idx}`} className="p-2.5 space-y-1">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-1.5 font-mono font-semibold text-slate-800">
                  {tc.ok ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                  ) : (
                    <XCircle className="h-3.5 w-3.5 text-rose-600" />
                  )}
                  {tc.name}
                </span>
                <span className="text-[11px] text-slate-500">{tc.duration_ms} ms</span>
              </div>
              <pre className="overflow-x-auto rounded bg-white p-1.5 text-[11px] text-slate-600 border border-slate-100">
                {JSON.stringify(tc.args)}
              </pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
