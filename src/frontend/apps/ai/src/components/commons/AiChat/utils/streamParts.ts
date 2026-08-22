import type { StreamEventPayload, StreamPart } from '../types';

let partSeq = 0;
const nextPartId = () => `sp-${Date.now()}-${++partSeq}`;

function findLastRunningToolIndex(parts: StreamPart[]): number {
  for (let i = parts.length - 1; i >= 0; i--) {
    const part = parts[i];
    if (part.kind === 'tool-task' && part.status === 'running') return i;
  }
  return -1;
}

function updateRunningTool(
  parts: StreamPart[],
  update: Partial<Extract<StreamPart, { kind: 'tool-task' }>>,
): StreamPart[] {
  const idx = findLastRunningToolIndex(parts);
  if (idx < 0) return parts;
  return parts.map((p, i) => (i === idx && p.kind === 'tool-task' ? { ...p, ...update } : p));
}

export function getFullTextFromParts(parts: StreamPart[]): string {
  return parts
    .filter((p): p is Extract<StreamPart, { kind: 'text' }> => p.kind === 'text')
    .map((p) => p.content)
    .join('');
}

const PLAN_JSON_FENCE_RE = /```plan\+json\s*[\s\S]*?```/gi;

/** Strip ```plan+json``` fences from assistant prose (card renders the plan). */
export function stripPlanJsonFence(text: string): string {
  return text
    .replace(PLAN_JSON_FENCE_RE, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

function stripPlanFenceFromTextParts(parts: StreamPart[]): StreamPart[] {
  return parts
    .map((p) =>
      p.kind === 'text'
        ? { ...p, content: stripPlanJsonFence(p.content) }
        : p,
    )
    .filter((p) => !(p.kind === 'text' && p.content.trim() === ''));
}

export function appendStreamPart(parts: StreamPart[], event: StreamEventPayload): StreamPart[] {
  const type = event.type ?? inferType(event);

  switch (type) {
    case 'delta': {
      const piece = event.delta ?? event.content ?? '';
      if (!piece) return parts;
      const last = parts[parts.length - 1];
      if (last?.kind === 'text') {
        return [...parts.slice(0, -1), { ...last, content: last.content + piece }];
      }
      return [...parts, { kind: 'text', id: nextPartId(), content: piece }];
    }

    case 'out': {
      if (event.out == null && event.content == null) return parts;
      const text = event.out ?? event.content ?? '';
      const withoutText = parts.filter((p) => p.kind !== 'text');
      return [...withoutText, { kind: 'text', id: nextPartId(), content: text }];
    }

    case 'tool': {
      if (!event.tool) return parts;
      if (event.phase === 'end') {
        const byId =
          event.tool_call_id != null && event.tool_call_id !== ''
            ? parts.findIndex(
                (p) =>
                  p.kind === 'tool-task' &&
                  p.status === 'running' &&
                  p.toolCallId === event.tool_call_id,
              )
            : -1;
        const idx =
          byId >= 0
            ? byId
            : parts.findIndex(
                (p) => p.kind === 'tool-task' && p.tool === event.tool && p.status === 'running',
              );
        if (idx < 0) return parts;
        const failed = event.success === false;
        return parts.map((p, i) =>
          i === idx && p.kind === 'tool-task'
            ? {
                ...p,
                status: failed ? ('failed' as const) : ('done' as const),
                message: failed ? event.message ?? p.message : undefined,
                toolCallId: event.tool_call_id ?? p.toolCallId,
              }
            : p,
        );
      }
      return [
        ...parts,
        {
          kind: 'tool-task',
          id: nextPartId(),
          tool: event.tool,
          toolCallId: event.tool_call_id,
          status: 'running',
        },
      ];
    }

    case 'status':
      if (!event.message) return parts;
      return updateRunningTool(parts, { message: event.message });

    case 'start':
      return [
        ...parts,
        {
          kind: 'system',
          id: nextPartId(),
          variant: 'start',
          threadId: event.thread_id,
        },
      ];

    case 'done': {
      const last = parts[parts.length - 1];
      if (last?.kind === 'system' && last.variant === 'done') return parts;
      return [...parts, { kind: 'system', id: nextPartId(), variant: 'done' }];
    }

    case 'stopped': {
      const last = parts[parts.length - 1];
      if (last?.kind === 'system' && last.variant === 'stopped') return parts;
      const withoutRunning = parts.map((p) =>
        p.kind === 'tool-task' && p.status === 'running' ? { ...p, status: 'failed' as const } : p,
      );
      return [
        ...withoutRunning,
        {
          kind: 'system',
          id: nextPartId(),
          variant: 'stopped',
          message: event.message,
        },
      ];
    }

    case 'error': {
      const idx = findLastRunningToolIndex(parts);
      if (idx >= 0) {
        return parts.map((p, i) =>
          i === idx && p.kind === 'tool-task'
            ? {
                ...p,
                status: 'failed' as const,
                message: event.message ?? p.message,
              }
            : p,
        );
      }
      return [
        ...parts,
        {
          kind: 'system',
          id: nextPartId(),
          variant: 'error',
          message: event.message,
        },
      ];
    }

    case 'event':
      return [
        ...parts,
        {
          kind: 'debug',
          id: nextPartId(),
          event: event.event,
          category: event.category,
          data: event.data,
        },
      ];

    case 'plan':
      return [
        ...stripPlanFenceFromTextParts(parts),
        {
          kind: 'plan',
          id: nextPartId(),
          title: event.title ?? '',
          markdown: event.markdown ?? event.content ?? '',
          todos: Array.isArray(event.todos) ? event.todos : [],
          risks: Array.isArray(event.risks) ? event.risks : [],
          version: typeof event.version === 'number' ? event.version : undefined,
          goal: event.goal,
          assumptions: Array.isArray(event.assumptions) ? event.assumptions : [],
          phases: Array.isArray(event.phases) ? event.phases : [],
          bindings: Array.isArray(event.bindings) ? event.bindings : [],
          openQuestions: Array.isArray(event.open_questions)
            ? event.open_questions
            : [],
        },
      ];

    case 'mode_suggestion':
      return [
        ...parts,
        {
          kind: 'mode-suggestion',
          id: nextPartId(),
          suggested: String(event.suggested ?? 'agent'),
          message: event.message,
        },
      ];

    default:
      return parts;
  }
}

function inferType(event: StreamEventPayload): string | undefined {
  if (event.delta || event.content) return 'delta';
  if (event.out) return 'out';
  if (event.tool) return 'tool';
  if (event.message && !event.tool) return 'status';
  return undefined;
}
