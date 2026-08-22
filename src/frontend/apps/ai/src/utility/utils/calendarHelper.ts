import moment from 'jalali-moment';

// Type definitions
interface DateObject {
  year: number;
  month: number;
  day: number;
}

interface TimeObject {
  hour: number | null;
  minute: number | null;
}

type Locale = 'fa' | 'en' | 'ar';
type DateInput = string | Date | number;

// Constants
const dayMilisecond: number = 24 * 60 * 60 * 1000;
const hourMilisecond: number = 60 * 60 * 1000;
const minuteMilisecond: number = 60 * 1000;
const secondMilisecond: number = 1000;

function miladiToJalali(date: DateInput, format: string = 'YYYY/MM/DD'): string | false {
  if (!date) {
    return 'Invalid Date';
  }
  try {
    return moment(date).locale('fa').format(format);
  } catch (error) {
    return false;
  }
}

function miladiToJalaliDateTime(
  dateTime: DateInput,
  format: string = 'YYYY/MM/DD HH:mm:ss',
  miladiFormat: string = 'YYYY-MM-DD HH:mm:ss',
): string | false | DateInput {
  if (!dateTime) return dateTime;

  try {
    return moment(dateTime, miladiFormat).locale('fa').format(format);
  } catch (error) {
    return false;
  }
}

const getDate = (date: Date = new Date()): string => {
  return `${date.getFullYear()}-${(date.getMonth() + 1)
    .toString()
    .padStart(2, '0')}-${date.getDate().toString().padStart(2, '0')}`;
};

const getTime = (date: Date | null | undefined): string => {
  return (
    (date &&
      `${date.getHours().toString().padStart(2, '0')}:${date
        .getMinutes()
        .toString()
        .padStart(2, '0')}:00`) ||
    ''
  );
};

const getDateTime = (time: string | null | undefined): Date | null => {
  if (time) {
    const timeSlice = time.split(':');
    const date = new Date();
    date.setHours(+timeSlice[0]);
    date.setMinutes(+timeSlice[1]);
    return date;
  }
  return null;
};

const dateObjectToString = (date: DateObject, separator: string = '-'): string => {
  return `${date.year}${separator}${date.month}${separator}${date.day}`;
};

const jalaliDateObject = (date: DateInput): DateObject | null => {
  if (!date) return null;
  const jDate = miladiToJalali(date, 'YYYY-MM-DD');
  if (typeof jDate === 'boolean') return null;
  const split = jDate.split('-');
  return { year: +split[0], month: +split[1], day: +split[2] };
};

const miladiDateObject = (date: DateInput): DateObject | null => {
  if (!date) return null;
  const jDate = moment(date).locale('en').format('YYYY-MM-DD');
  const split = jDate.split('-');
  return { year: +split[0], month: +split[1], day: +split[2] };
};

const jalaliToMiladiDate = (
  date: string,
  jalaliFormat: string = 'YYYY/MM/DD',
  miladiFormat: string = 'YYYY-MM-DD'
): string => {
  return moment.from(date, 'fa', jalaliFormat).locale('en').format(miladiFormat);
};

const toMiladi = (
  local: Locale = 'fa',
  date: DateObject | null,
  format: string | null = 'YYYY-MM-DD'
): string | moment.Moment | null => {
  if (!date) {
    return null;
  }
  const c = moment.from(`${date.year}-${date.month}-${date.day}`, local, 'YYYY-MM-DD').locale('en');
  if (format) return c.format(format);
  return c;
};

const toMiladiObject = (local: Locale = 'fa', date: DateObject | null): moment.Moment | null => {
  return toMiladi(local, date, null) as moment.Moment | null;
};

const miladiToMiladiFullDateTime = (date: DateInput): string => {
  return moment(date).locale('en').format();
};

const isInPast = (date: DateInput): boolean => {
  return Boolean(date && new Date(date).getTime() <= Date.now());
};

const isInNext = (date: DateInput): boolean => {
  return Boolean(date && new Date(date).getTime() > Date.now());
};

const isIn = (fromDate: DateInput, toDate: DateInput): boolean => {
  return Boolean(fromDate && toDate && isInPast(fromDate) && isInNext(toDate));
};

const duration = (fromDate: DateInput, toDate: DateInput): string => {
  const diff = Math.abs(new Date(toDate).getTime() - new Date(fromDate).getTime());
  return timestamp(diff);
};

const timestamp = (diff: number): string => {
  const day = Math.floor(diff / dayMilisecond);
  const hour = Math.floor((diff % dayMilisecond) / hourMilisecond);
  const minute = Math.floor((diff % hourMilisecond) / minuteMilisecond);
  const second = Math.floor((diff % minuteMilisecond) / secondMilisecond);
  return `${day}:${hour.toString().padStart(2, '0')}:${minute
    .toString()
    .padStart(2, '0')}:${second.toString().padStart(2, '0')}`;
};

function convertDate(
  dateString: string | null | undefined,
  loc?: Locale,
  format?: string
): string | undefined {
  if (!dateString) return;
  const date = new Date(dateString);

  if (isNaN(date.getTime())) {
    throw new Error('Invalid Date');
  }

  if (date.getFullYear() < 100) {
    alert('Invalid Date');
  }

  const language = localStorage.getItem('i18nextLng') as Locale | null;
  const locale: Locale = loc || language || 'fa';

  const languageFormats: Record<Locale, string> = {
    fa: 'YYYY/MM/DD',
    en: 'YYYY-MM-DD',
    ar: 'YYYY/MM/DD',
  };

  const selectedFormat = format || languageFormats[locale];

  if (!loc && language) {
    return moment(date).locale(language).format(selectedFormat);
  } else if (locale) {
    return moment(date)
      ?.locale(locale)
      ?.format(format ?? 'YYYY-MM-DD');
  }
}

function extractHourAndMinute(time: DateInput | null | undefined): TimeObject {
  if (!time) return { hour: null, minute: null };
  const date = new Date(time);
  return { hour: date.getHours(), minute: date.getMinutes() };
}

export {
  miladiToJalali,
  miladiToJalaliDateTime,
  getDate,
  getTime,
  getDateTime,
  jalaliDateObject,
  isInPast,
  isInNext,
  isIn,
  duration,
  timestamp,
  dayMilisecond,
  hourMilisecond,
  minuteMilisecond,
  secondMilisecond,
  jalaliToMiladiDate,
  dateObjectToString,
  toMiladi,
  toMiladiObject,
  miladiDateObject,
  miladiToMiladiFullDateTime,
  convertDate,
  extractHourAndMinute,
};
