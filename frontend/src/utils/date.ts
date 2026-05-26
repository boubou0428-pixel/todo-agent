/** 日期工具函数 */

import dayjs from 'dayjs';
import relativeTime from 'dayjs/plugin/relativeTime';
import 'dayjs/locale/zh-cn';

dayjs.extend(relativeTime);
dayjs.locale('zh-cn');

/** 格式化 ISO8601 日期为本地可读格式 */
export function formatDate(dateStr: string | null): string {
  if (!dateStr) return '';
  return dayjs(dateStr).format('YYYY-MM-DD');
}

/** 格式化日期时间 */
export function formatDateTime(dateStr: string | null): string {
  if (!dateStr) return '';
  return dayjs(dateStr).format('YYYY-MM-DD HH:mm');
}

/** 相对时间 */
export function fromNow(dateStr: string | null): string {
  if (!dateStr) return '';
  return dayjs(dateStr).fromNow();
}

/** 判断是否已过期 */
export function isOverdue(dateStr: string | null): boolean {
  if (!dateStr) return false;
  return dayjs(dateStr).isBefore(dayjs(), 'day');
}

/** 判断是否今日到期 */
export function isDueToday(dateStr: string | null): boolean {
  if (!dateStr) return false;
  return dayjs(dateStr).isSame(dayjs(), 'day');
}

/** 判断是否本周到期 */
export function isDueThisWeek(dateStr: string | null): boolean {
  if (!dateStr) return false;
  const endOfWeek = dayjs().endOf('week');
  const startOfWeek = dayjs().startOf('week');
  const d = dayjs(dateStr);
  return d.isAfter(startOfWeek) && d.isBefore(endOfWeek) || d.isSame(startOfWeek, 'day') || d.isSame(endOfWeek, 'day');
}
