import mermaid from 'mermaid';
import { useEffect, useId, useRef, useState } from 'react';

import { MermaidDiagramViewer } from './MermaidDiagramViewer';

const RENDER_DEBOUNCE_MS = 250;

let mermaidReady = false;

function initMermaid() {
  if (mermaidReady) return;
  const isDark =
    typeof document !== 'undefined' &&
    (document.documentElement.classList.contains('dark') ||
      document.body.classList.contains('dark'));
  mermaid.initialize({
    startOnLoad: false,
    theme: isDark ? 'dark' : 'default',
    securityLevel: 'strict',
    flowchart: {
      useMaxWidth: true,
      htmlLabels: true,
    },
  });
  mermaidReady = true;
}

type MermaidBlockProps = {
  chart: string;
};

export const MermaidBlock = ({ chart }: MermaidBlockProps) => {
  const [error, setError] = useState<string | null>(null);
  const [svgContent, setSvgContent] = useState<string | null>(null);
  const renderId = useId().replace(/:/g, '');
  const renderSeqRef = useRef(0);

  useEffect(() => {
    let cancelled = false;
    const source = chart.trim();

    if (source.length === 0) {
      setSvgContent(null);
      return;
    }

    const timer = window.setTimeout(() => {
      const seq = ++renderSeqRef.current;

      const render = async () => {
        initMermaid();
        try {
          const { svg } = await mermaid.render(`mermaid-${renderId}-${String(seq)}`, source);
          if (cancelled || seq !== renderSeqRef.current) return;
          setSvgContent(svg);
          setError(null);
        } catch (err) {
          if (cancelled || seq !== renderSeqRef.current) return;
          setSvgContent(null);
          setError(err instanceof Error ? err.message : 'Mermaid render failed');
        }
      };

      void render();
    }, RENDER_DEBOUNCE_MS);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [chart, renderId]);

  const hasError = error !== null && error.length > 0;

  return (
    <div className='my-2' dir='ltr'>
      {svgContent !== null && !hasError ? <MermaidDiagramViewer svg={svgContent} /> : null}
      {hasError ? (
        <div className='rounded border border-amber-300/80 bg-amber-50/90 p-2 dark:border-amber-700 dark:bg-amber-950/30'>
          <p className='mb-1 text-[10px] text-amber-800 dark:text-amber-200'>Mermaid</p>
          <p className='mb-1 text-[10px] text-amber-700 dark:text-amber-300'>{error}</p>
          <pre className='overflow-x-auto whitespace-pre-wrap text-[10px] text-gray-700 dark:text-gray-300'>
            {chart}
          </pre>
        </div>
      ) : null}
    </div>
  );
};
