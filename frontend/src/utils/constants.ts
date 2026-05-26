/** 常量定义 */

/** 任务状态配置 */
export const TASK_STATUS_CONFIG = {
  idea: { label: '想法', color: '#9e9e9e', emoji: '💡' },
  todo: { label: '待办', color: '#2196f3', emoji: '📋' },
  in_progress: { label: '进行中', color: '#ff9800', emoji: '🔄' },
  done: { label: '已完成', color: '#4caf50', emoji: '✅' },
} as const;

/** 优先级配置 */
export const PRIORITY_CONFIG = {
  high: { label: '高', color: '#f44336', emoji: '🔴' },
  medium: { label: '中', color: '#ff9800', emoji: '🟡' },
  low: { label: '低', color: '#4caf50', emoji: '🟢' },
} as const;

/** 状态流转规则 */
export const VALID_TRANSITIONS: Record<string, string[]> = {
  idea: ['todo'],
  todo: ['in_progress', 'idea'],
  in_progress: ['done'],
  done: [],
};

/** 分组定义 */
export const TASK_GROUPS = {
  today: { label: '今日到期', emoji: '🔴', color: '#f44336' },
  thisWeek: { label: '本周', emoji: '🟡', color: '#ff9800' },
  later: { label: '稍后', emoji: '🟢', color: '#4caf50' },
  ideaPool: { label: '想法池', emoji: '💡', color: '#9e9e9e' },
} as const;
