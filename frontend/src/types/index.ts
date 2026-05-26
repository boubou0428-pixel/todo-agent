/** 统一 API 响应格式 */
export interface APIResponse<T> {
  code: number;
  data: T | null;
  message: string;
}

/** 任务状态 */
export type TaskStatus = 'idea' | 'todo' | 'in_progress' | 'done';

/** 任务优先级 */
export type TaskPriority = 'low' | 'medium' | 'high';

/** 任务 */
export interface Task {
  id: number;
  title: string;
  description: string | null;
  assignee: string | null;
  due_date: string | null;
  priority: TaskPriority;
  status: TaskStatus;
  source: string | null;
  source_detail: string | null;
  sort_order: number;
  created_at: string | null;
  updated_at: string | null;
  completed_at: string | null;
}

/** 创建任务请求 */
export interface TaskCreate {
  title: string;
  description?: string | null;
  assignee?: string | null;
  due_date?: string | null;
  priority?: TaskPriority;
  status?: TaskStatus;
  source?: string | null;
  source_detail?: string | null;
}

/** 更新任务请求 */
export interface TaskUpdate {
  title?: string;
  description?: string | null;
  assignee?: string | null;
  due_date?: string | null;
  priority?: TaskPriority;
  status?: TaskStatus;
}

/** LLM 解析出的任务项 */
export interface ParsedTaskItem {
  title: string;
  description?: string | null;
  assignee?: string | null;
  due_date?: string | null;
  priority?: TaskPriority;
}

/** 成员 */
export interface Member {
  id: number;
  name: string;
  wecom_id: string | null;
}

/** 创建成员请求 */
export interface MemberCreate {
  name: string;
  wecom_id?: string | null;
}

/** 更新成员请求 */
export interface MemberUpdate {
  name?: string;
  wecom_id?: string | null;
}

/** 解析反馈 */
export interface ParseFeedback {
  id: number;
  source_text: string | null;
  ai_result: string | null;
  feedback_type: 'missing' | 'wrong' | 'other';
  correction: string | null;
  created_at: string | null;
}

/** 创建反馈请求 */
export interface FeedbackCreateRequest {
  source_text?: string | null;
  ai_result?: string | null;
  feedback_type: 'missing' | 'wrong' | 'other';
  correction?: string | null;
}
