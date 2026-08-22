import { useEffect, useState, type RefObject } from "react";

/** زیر کمتر از این مقدار → فقط آیکن؛ بیشتر → عنوان provider هم نمایش داده می‌شود. */
const DEFAULT_EXPANDED_MIN_WIDTH = 400;

/**
 * عرض یک container را با ResizeObserver دنبال می‌کند.
 * برای تب/پنل چت که با viewport هم‌عرض نیست مناسب است.
 */
export function useContainerExpanded(
  containerRef: RefObject<HTMLElement | null>,
  minWidth = DEFAULT_EXPANDED_MIN_WIDTH
): boolean {
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const update = (width: number) => {
      setExpanded(width >= minWidth);
    };

    update(el.getBoundingClientRect().width);

    const observer = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry) return;
      update(entry.contentRect.width);
    });

    observer.observe(el);
    return () => observer.disconnect();
  }, [containerRef, minWidth]);

  return expanded;
}
