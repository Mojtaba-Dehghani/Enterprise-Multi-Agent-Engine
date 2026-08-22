import { describe, expect, it } from 'vitest';

import { appendStreamPart } from './streamParts';
import type { StreamPart } from '../types';

describe('appendStreamPart tool_call_id', () => {
  it('stores toolCallId on tool start and keeps it on end', () => {
    let parts: StreamPart[] = [];
    parts = appendStreamPart(parts, {
      type: 'tool',
      phase: 'start',
      tool: 'import_swagger',
      tool_call_id: 'call_abc',
    });

    expect(parts).toHaveLength(1);
    expect(parts[0]).toMatchObject({
      kind: 'tool-task',
      tool: 'import_swagger',
      toolCallId: 'call_abc',
      status: 'running',
    });

    parts = appendStreamPart(parts, {
      type: 'tool',
      phase: 'end',
      tool: 'import_swagger',
      tool_call_id: 'call_abc',
      success: true,
    });

    expect(parts[0]).toMatchObject({
      kind: 'tool-task',
      toolCallId: 'call_abc',
      status: 'done',
    });
  });

  it('matches end event by tool_call_id when multiple tools share a name', () => {
    let parts: StreamPart[] = [];
    parts = appendStreamPart(parts, {
      type: 'tool',
      phase: 'start',
      tool: 'same_tool',
      tool_call_id: 'call_1',
    });
    parts = appendStreamPart(parts, {
      type: 'tool',
      phase: 'start',
      tool: 'same_tool',
      tool_call_id: 'call_2',
    });

    parts = appendStreamPart(parts, {
      type: 'tool',
      phase: 'end',
      tool: 'same_tool',
      tool_call_id: 'call_2',
      success: false,
      message: 'boom',
    });

    expect(parts[0]).toMatchObject({ status: 'running', toolCallId: 'call_1' });
    expect(parts[1]).toMatchObject({
      status: 'failed',
      toolCallId: 'call_2',
      message: 'boom',
    });
  });
});
