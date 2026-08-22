import type { AiChatEndpoint } from './types';

/**
 * مودهای کاری دستیار. مصرف‌کننده‌ها فقط همین enum را می‌فرستند و بقیه‌ی جزئیات
 * (endpoint، promptها، متن‌های پیش‌فرض) اینجا هندل می‌شود. واکنش به پایان ابزارها
 * (invalidate کردن queryها) به عهده‌ی خود اپ مصرف‌کننده است.
 */
export enum AiChatMode {
  /** ساخت/ویرایش خود اپ و سپس ادامهٔ ساخت داخل آن. */
  APP_CREATE = 'APP_CREATE',
  /** ساخت کامپوننت/صفحه/لیاوت جدید در یک اپ. */
  COMPONENT_CREATE = 'COMPONENT_CREATE',
  /** ساخت/مدیریت صفحه در یک اپ (همان agent ساخت کامپوننت، با تمرکز روی صفحه). */
  PAGE_CREATE = 'PAGE_CREATE',
  /** ساخت/مدیریت قالب (layout) در یک اپ (همان agent، با تمرکز روی قالب). */
  LAYOUT_CREATE = 'LAYOUT_CREATE',
  /** طراحی داخل یک کامپوننت موجود (element/state/property). */
  COMPONENT_DESIGN = 'COMPONENT_DESIGN',
  /** ویرایش سورس کد کامپوننت custom-code. */
  COMPONENT_CODE = 'COMPONENT_CODE',
  /** مدیریت سرویس‌های بکند (CRUD + درون‌ریزی swagger) و گروه‌های عملیات. */
  API_SERVICE = 'API_SERVICE',
  /** ساخت/ویرایش محصول KCS در یک پروژه و سپس ادامهٔ ساخت اپ‌ها. */
  PRODUCT_CREATE = 'PRODUCT_CREATE',
  /** ساخت/ویرایش راهکار (project) در workspace و سپس ادامهٔ ساخت محصول/اپ. */
  PROJECT_CREATE = 'PROJECT_CREATE',
  /** ساخت/مدیریت میکروسرویس در یک پروژه. */
  MICROSERVICE_CREATE = 'MICROSERVICE_CREATE',
  /** ساخت/مدیریت حوزه کسب‌وکار داخل یک میکروسرویس. */
  BOUNDED_CONTEXT_CREATE = 'BOUNDED_CONTEXT_CREATE',
  /** ساخت/مدیریت موجودیت داخل یک حوزه کسب‌وکار. */
  ENTITY_CREATE = 'ENTITY_CREATE',
  /** ساخت/مدیریت گروه ApplicationService داخل یک حوزه کسب‌وکار. */
  API_GROUP_CREATE = 'API_GROUP_CREATE',
  /** ساخت/مدیریت ApplicationService داخل یک API Group. */
  APPLICATION_SERVICE_CREATE = 'APPLICATION_SERVICE_CREATE',
  /** طراحی و ویرایش ApplicationService انتخاب‌شده در محیط Service Builder. */
  APPLICATION_SERVICE_DESIGN = 'APPLICATION_SERVICE_DESIGN',
  /** ساخت/مدیریت فرایند (Workflow) داخل یک حوزه کسب‌وکار. */
  WORKFLOW_CREATE = 'WORKFLOW_CREATE',
  /** ساخت/مدیریت پرونده (Case Type) داخل یک حوزه کسب‌وکار. */
  CASE_TYPE_CREATE = 'CASE_TYPE_CREATE',
  /** ساخت/ویرایش سیستم طراحی (رنگ‌ها و variantهای المان). */
  DESIGN_SYSTEM_CREATE = 'DESIGN_SYSTEM_CREATE',
  /** ساخت/ویرایش داده‌های عمومی (App Store). */
  PUBLIC_DATA_CREATE = 'PUBLIC_DATA_CREATE',
}

export type AiChatPreset = {
  endpoint: AiChatEndpoint;
  multiThread: boolean;
  suggestedPrompts: readonly string[];
  /** آیا UI انتخاب Figma و ارسال توکن آن برای این مود فعال باشد؟ */
  figmaEnabled?: boolean;
  /**
   * آیا دکمهٔ آپلود فایل در چت فعال باشد؟
   * پیش‌فرض `true`؛ فقط برای مودهایی که نباید آپلود داشته باشند `false` بگذارید.
   */
  allowUpload?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
};

/** نگاشت هر مود به پیکربندی کامل آن. */
export const AI_CHAT_PRESETS: Record<AiChatMode, AiChatPreset> = {
  [AiChatMode.APP_CREATE]: {
    endpoint: '/app/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک اپ جدید بساز',
      'لیست اپ‌ها را نشان بده',
      'تنظیمات این اپ را ویرایش کن',
      'صفحهٔ پیش‌فرض اپ را تنظیم کن',
    ],
    emptyTitle: 'ساخت اپ با AI',
    emptyDescription: 'توضیح بده چه اپی می‌خوای بسازم. من برات می‌سازم و بعد ادامهٔ ساختش را انجام می‌دهم.',
  },
  [AiChatMode.PUBLIC_DATA_CREATE]: {
    endpoint: '/app-store/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک داده عمومی جدید بساز',
      'لیست داده‌های عمومی را نشان بده',
      'فیلدهای این داده عمومی را ویرایش کن',
      'متدهای این داده عمومی را تغییر بده',
    ],
    emptyTitle: 'مدیریت داده‌های عمومی با AI',
    emptyDescription:
      'توضیح بده چه داده عمومی (App Store) نیاز داری. من می‌توانم آن را بسازم، پراپرتی‌ها و متدهایش را تعریف کنم.',
  },
  [AiChatMode.COMPONENT_CREATE]: {
    endpoint: '/component/create/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'لیست صفحات این اپ را نشان بده',
      'یک کامپوننت جدید بساز',
      'ساختار layoutهای اپ را توضیح بده',
      'کامپوننت‌های موجود در اپ را لیست کن',
    ],
    emptyTitle: 'ساخت کامپوننت با AI',
    emptyDescription: 'توضیح بده چه کامپوننتی می‌خوای بسازم. من برات طراحی و ایجادش می‌کنم.',
  },
  [AiChatMode.PAGE_CREATE]: {
    endpoint: '/component/create/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک صفحهٔ جدید بساز',
      'لیست صفحات این اپ را نشان بده',
      'یک صفحه با مسیر /product/:productId بساز',
      'این صفحه را به یک layout وصل کن',
    ],
    emptyTitle: 'ساخت صفحه با AI',
    emptyDescription: 'توضیح بده چه صفحه‌ای می‌خوای بسازم. مسیر و قالبش را هم می‌توانم تنظیم کنم.',
  },
  [AiChatMode.LAYOUT_CREATE]: {
    endpoint: '/component/create/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک قالب (layout) جدید بساز',
      'لیست قالب‌های این اپ را نشان بده',
      'یک قالب اصلی با مسیر / بساز',
      'این قالب را به چند صفحه اختصاص بده',
    ],
    emptyTitle: 'ساخت قالب با AI',
    emptyDescription: 'توضیح بده چه قالبی می‌خوای بسازم. می‌توانم مسیر و صفحات مرتبطش را هم تنظیم کنم.',
  },
  [AiChatMode.COMPONENT_DESIGN]: {
    endpoint: '/component/design/streamquery',
    multiThread: true,
    figmaEnabled: true,
    suggestedPrompts: [
      'ساختار این کامپوننت را خلاصه کن و دیاگرام این کامپوننت رو بده ',
      'یک دکمه با متن «ثبت» به کامپوننت اضافه کن',
      'لیست stateهای این کامپوننت را نشان بده',
      'یک property جدید با نام تست بساز',
    ],
  },
  [AiChatMode.COMPONENT_CODE]: {
    endpoint: '/component/code/streamquery',
    multiThread: true,
    suggestedPrompts: [
      'کد فعلی این کامپوننت را بخوان و خلاصه کن',
      'یک دکمه با onClick به کد اضافه کن',
      'خطاهای احتمالی کد را بررسی کن',
      'کد را refactor کن و خواناترش کن',
    ],
    emptyDescription:
      'هر سوالی درباره کد این کامپوننت custom-code داری بپرس — می‌توانم کد را بخوانم و ویرایش کنم.',
  },
  [AiChatMode.API_SERVICE]: {
    endpoint: '/service/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'فایل swagger را آپلود و سرویس‌هایش را import کن',
      'یک سرویس GET با مسیر /users/:userId بساز',
      'لیست سرویس‌های این اپ را نشان بده',
      'یک گروه عملیات جدید بساز',
    ],
    emptyTitle: 'مدیریت سرویس‌ها با AI',
    emptyDescription:
      'فایل swagger را آپلود کن یا سرویس را توضیح بده تا برایت بسازم، ویرایش یا حذف کنم. گروه‌های عملیات را هم می‌توانم مدیریت کنم.',
  },
  [AiChatMode.PRODUCT_CREATE]: {
    endpoint: '/product/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک محصول جدید بساز',
      'لیست محصولات این پروژه را نشان بده',
      'یک محصول با نام فارسی و انگلیسی بساز',
      'برای این محصول یک اپ جدید بساز',
    ],
    emptyTitle: 'ساخت محصول با AI',
    emptyDescription:
      'توضیح بده چه محصولی می‌خوای بسازم. من محصول را ایجاد می‌کنم و در صورت نیاز اپ‌های داخلش را هم می‌سازم.',
  },
  [AiChatMode.PROJECT_CREATE]: {
    endpoint: '/project/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک راهکار جدید بساز',
      'لیست راهکارهای موجود را نشان بده',
      'یک راهکار با نام فارسی و انگلیسی بساز',
      'برای این راهکار یک محصول و اپ بساز',
    ],
    emptyTitle: 'ساخت راهکار با AI',
    emptyDescription:
      'توضیح بده چه راهکاری می‌خوای بسازم. من پروژه را ایجاد می‌کنم و در صورت نیاز محصول و اپ‌های داخلش را هم می‌سازم.',
  },
  [AiChatMode.MICROSERVICE_CREATE]: {
    endpoint: '/microservice/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک میکروسرویس جدید بساز',
      'لیست میکروسرویس‌های این پروژه را نشان بده',
      'یک میکروسرویس با نام فارسی و انگلیسی بساز',
      'برای این میکروسرویس یک حوزه کسب‌وکار بساز',
    ],
    emptyTitle: 'ساخت میکروسرویس با AI',
    emptyDescription:
      'توضیح بده چه میکروسرویسی می‌خوای بسازم. بعد از ساخت می‌توانم حوزه کسب‌وکار، موجودیت و ApplicationService هم اضافه کنم.',
  },
  [AiChatMode.BOUNDED_CONTEXT_CREATE]: {
    endpoint: '/bounded-context/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک حوزه کسب‌وکار جدید بساز',
      'لیست حوزه‌های این میکروسرویس را نشان بده',
      'یک موجودیت داخل این حوزه بساز',
      'یک گروه ApplicationService جدید بساز',
    ],
    emptyTitle: 'ساخت حوزه کسب‌وکار با AI',
    emptyDescription:
      'توضیح بده چه حوزه‌ای می‌خوای بسازم. می‌توانم موجودیت، گروه ApplicationService، فرایند و پرونده هم اضافه کنم.',
  },
  [AiChatMode.ENTITY_CREATE]: {
    endpoint: '/entity/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک موجودیت جدید بساز',
      'لیست موجودیت‌های این حوزه را نشان بده',
      'یک موجودیت با فیلدهای نام، کد و تاریخ بساز',
      'برای این موجودیت ApplicationServiceهای CRUD بساز',
    ],
    emptyTitle: 'ساخت موجودیت با AI',
    emptyDescription:
      'توضیح بده چه موجودیتی می‌خوای بسازم. فیلدها و ویژگی‌هایش را هم می‌توانم تنظیم کنم.',
  },
  [AiChatMode.API_GROUP_CREATE]: {
    endpoint: '/api-group/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک گروه ApplicationService جدید بساز',
      'لیست گروه‌های ApplicationService این حوزه را نشان بده',
      'یک گروه برای ApplicationServiceهای عمومی بساز',
      'یک ApplicationService عمومی داخل این گروه بساز',
    ],
    emptyTitle: 'ساخت گروه ApplicationService با AI',
    emptyDescription:
      'توضیح بده چه گروه ApplicationService می‌خوای بسازم. ApplicationServiceهای داخلش را هم می‌توانم اضافه کنم.',
  },
  [AiChatMode.APPLICATION_SERVICE_CREATE]: {
    endpoint: '/application-service/create/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک ApplicationService جدید بساز',
      'لیست ApplicationServiceهای این گروه را نشان بده',
      'یک ApplicationService عمومی بساز',
      'DTO ورودی و خروجی این ApplicationService را طراحی کن',
    ],
    emptyTitle: 'ساخت ApplicationService با AI',
    emptyDescription:
      'توضیح بده چه ApplicationService می‌خوای بسازم. DTOها، CodeFlow و مقداردهی‌های آن را هم می‌توانم طراحی کنم.',
  },
  [AiChatMode.APPLICATION_SERVICE_DESIGN]: {
    endpoint: '/application-service/design/streamquery',
    multiThread: true,
    suggestedPrompts: [
      'گراف و جریان اجرای همین ApplicationService را خلاصه کن',
      'ورودی‌ها و خروجی‌های همین ApplicationService را بررسی کن',
      'المان‌های CodeFlow فعلی را به‌ترتیب اجرا فهرست کن',
      'یک مرحله اعتبارسنجی به جریان فعلی اضافه کن',
    ],
    emptyTitle: 'دستیار طراحی عملیات',
    emptyDescription:
      'درباره ساختار، DTOها، CodeFlow و مقداردهی‌های همین ApplicationService بپرس یا تغییر موردنظرت را بگو.',
  },
  [AiChatMode.WORKFLOW_CREATE]: {
    endpoint: '/workflow/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک فرایند جدید بساز',
      'یک فرایند تأیید درخواست با BPMN بساز',
      'فایل BPMN را import کن',
      'فرایند را به موجودیت وصل کن',
    ],
    emptyTitle: 'ساخت فرایند با AI',
    emptyDescription:
      'توضیح بده چه فرایندی می‌خوای بسازم. می‌توانم فرایند را ایجاد و در صورت نیاز BPMN هم import کنم.',
  },
  [AiChatMode.CASE_TYPE_CREATE]: {
    endpoint: '/case-type/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک پرونده جدید بساز',
      'یک پرونده با موجودیت اصلی بساز',
      'فایل CMMN را import کن',
      'پرونده مشتری با نام فارسی و انگلیسی بساز',
    ],
    emptyTitle: 'ساخت پرونده با AI',
    emptyDescription:
      'توضیح بده چه پرونده‌ای می‌خوای بسازم. می‌توانم پرونده را ایجاد و در صورت نیاز CMMN هم import کنم.',
  },
  [AiChatMode.DESIGN_SYSTEM_CREATE]: {
    endpoint: '/design-system/streamquery',
    multiThread: false,
    suggestedPrompts: [
      'یک سیستم طراحی جدید بساز',
      'لیست سیستم‌های طراحی را نشان بده',
      'رنگ primary را در تم روشن و تیره تنظیم کن',
      'variant دکمه Submit و Cancel بساز',
      'این سیستم طراحی را به اپ وصل کن',
    ],
    emptyTitle: 'ساخت سیستم طراحی با AI',
    emptyDescription:
      'توضیح بده چه تم و رنگ‌هایی می‌خوای. من سیستم طراحی را می‌سازم، رنگ‌ها و variantها را تنظیم می‌کنم و در صورت نیاز به اپ وصل می‌کنم.',
  },
};
