import { createRoot, type Root } from "react-dom/client";

import { AiChatPanel } from "@/components/commons/AiChat";
import { AiChatMode } from "@/components/commons/AiChat/constants";
import ExposeAppProvider from "@/utility/appProviders/ExposeAppProvider";

export type AiChatRemoteProps = {
  /** مود کاری دستیار (مثلاً COMPONENT_CREATE). تمام جزئیات داخل اپ ai هندل می‌شود. */
  mode: AiChatMode;
  componentId?: string;
  appId?: string;
  projectId?: string;
  microserviceId?: string;
  applicationServiceId?: string;
  boundedContextId?: string;
  apiGroupId?: string;
  entityId?: string;
  mainEntityId?: string;
  /** آیا کاربر بتواند فایل آپلود کند؟ اگر نیاید از preset مود (پیش‌فرض true) استفاده می‌شود. */
  allowUpload?: boolean;
  className?: string;
  emptyTitle?: string;
  emptyDescription?: string;
  /** در پایان هر tool call فراخوانی می‌شود؛ اپ مصرف‌کننده تصمیم می‌گیرد چه چیزی refresh شود. */
  onToolEnd?: (tool: string) => void;
  /** در پایان کل پاسخ LLM برای یک پرامپت فراخوانی می‌شود. */
  onMutationComplete?: () => void;
};

export function render(domNode: HTMLDivElement, props: AiChatRemoteProps) {
  const root: Root = createRoot(domNode);

  root.render(
    <ExposeAppProvider>
      <AiChatPanel {...props} />
    </ExposeAppProvider>,
  );

  return () => {
    root.unmount();
  };
}
