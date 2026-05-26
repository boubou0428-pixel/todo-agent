import client from './client';
import type { APIResponse, Task, TaskCreate, TaskUpdate } from '../types';

/** 获取任务列表 */
export async function listTasks(params?: {
  status?: string;
  assignee?: string;
  priority?: string;
  source?: string;
}): Promise<APIResponse<Task[]>> {
  const res = await client.get('/tasks', { params });
  return res.data;
}

/** 获取单个任务 */
export async function getTask(taskId: number): Promise<APIResponse<Task>> {
  const res = await client.get(`/tasks/${taskId}`);
  return res.data;
}

/** 创建任务 */
export async function createTask(data: TaskCreate): Promise<APIResponse<Task>> {
  const res = await client.post('/tasks', data);
  return res.data;
}

/** 更新任务 */
export async function updateTask(taskId: number, data: TaskUpdate): Promise<APIResponse<Task>> {
  const res = await client.put(`/tasks/${taskId}`, data);
  return res.data;
}

/** 更新任务状态 */
export async function patchTaskStatus(taskId: number, status: string): Promise<APIResponse<Task>> {
  const res = await client.patch(`/tasks/${taskId}/status`, null, { params: { status } });
  return res.data;
}

/** 删除任务 */
export async function deleteTask(taskId: number): Promise<APIResponse<null>> {
  const res = await client.delete(`/tasks/${taskId}`);
  return res.data;
}

/** 批量更新任务排序 */
export async function reorderTasks(items: { id: number; sort_order: number }[]): Promise<APIResponse<null>> {
  const res = await client.patch('/tasks/reorder', { items });
  return res.data;
}
