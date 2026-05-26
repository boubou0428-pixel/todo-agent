import client from './client';
import type { APIResponse, ParsedTaskItem, Task, ParseFeedback, FeedbackCreateRequest } from '../types';

/** 解析会议纪要 */
export async function parseMeeting(content: string): Promise<APIResponse<ParsedTaskItem[]>> {
  const res = await client.post('/parse/meeting', { content });
  return res.data;
}

/** 上传会议纪要文档解析（.docx / .txt / .md），支持多文件 */
export async function uploadMeetingDoc(files: File[]): Promise<APIResponse<ParsedTaskItem[]>> {
  const formData = new FormData();
  files.forEach(f => formData.append('files', f));
  const res = await client.post('/parse/upload-meeting', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000,
  });
  return res.data;
}

/** 快速录入解析 */
export async function parseQuickNote(content: string): Promise<APIResponse<ParsedTaskItem>> {
  const res = await client.post('/parse/quick-note', { content });
  return res.data;
}

/** 确认解析结果入库 */
export async function confirmTasks(
  tasks: ParsedTaskItem[],
  source: string = 'meeting'
): Promise<APIResponse<Task[]>> {
  const res = await client.post('/parse/confirm', { tasks, source });
  return res.data;
}

/** 音频文件信息 */
export interface AudioFileInfo {
  filename: string;
  filepath: string;
  size_mb: number;
  modified: string;
}

/** 录音解析结果 */
export interface AudioParseResult {
  transcript: string;
  tasks: ParsedTaskItem[];
  file_path?: string;
  filename?: string;
}

/** 扫描本地文件夹中的音频文件 */
export async function scanAudioDirectory(directory: string): Promise<APIResponse<AudioFileInfo[]>> {
  const res = await client.post('/audio/scan-directory', { directory });
  return res.data;
}

/** 录音转文字（仅 ASR） */
export async function transcribeAudio(filePath: string): Promise<APIResponse<{ transcript: string; file_path: string }>> {
  const res = await client.post('/audio/audio-transcribe', { file_path: filePath });
  return res.data;
}

/** 录音一键解析（ASR + LLM） */
export async function parseAudio(filePath: string): Promise<APIResponse<AudioParseResult>> {
  const res = await client.post('/audio/audio-parse', { file_path: filePath });
  return res.data;
}

/** 上传音频文件一键解析 */
export async function uploadAndParseAudio(file: File): Promise<APIResponse<AudioParseResult>> {
  const formData = new FormData();
  formData.append('file', file);
  const res = await client.post('/audio/audio-upload-parse', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 300000, // 5分钟超时
  });
  return res.data;
}

// ===== 自动监控 API =====

/** 监控目录 */
export interface WatchDirectory {
  id: number;
  path: string;
  enabled: boolean;
  recursive: boolean;
  auto_parse: boolean;
  last_scanned_at: string | null;
  created_at: string | null;
}

/** 扫描日志 */
export interface ScanLog {
  id: number;
  filepath: string;
  filename: string;
  file_type: 'audio' | 'text';
  directory: string;
  status: 'pending' | 'processing' | 'parsed' | 'failed';
  file_size_mb: number | null;
  tasks_count: number;
  error_message: string | null;
  created_at: string | null;
  processed_at: string | null;
}

/** 监控状态 */
export interface WatcherStatus {
  is_running: boolean;
  interval_seconds: number;
}

/** 获取所有监控目录 */
export async function listWatchDirectories(): Promise<APIResponse<WatchDirectory[]>> {
  const res = await client.get('/watcher/directories');
  return res.data;
}

/** 添加监控目录 */
export async function createWatchDirectory(
  path: string,
  recursive: boolean = true,
  auto_parse: boolean = true
): Promise<APIResponse<WatchDirectory>> {
  const res = await client.post('/watcher/directories', { path, recursive, auto_parse });
  return res.data;
}

/** 更新监控目录 */
export async function updateWatchDirectory(
  id: number,
  data: { enabled?: boolean; recursive?: boolean; auto_parse?: boolean }
): Promise<APIResponse<WatchDirectory>> {
  const res = await client.put(`/watcher/directories/${id}`, data);
  return res.data;
}

/** 删除监控目录 */
export async function deleteWatchDirectory(id: number): Promise<APIResponse<null>> {
  const res = await client.delete(`/watcher/directories/${id}`);
  return res.data;
}

/** 手动触发扫描 */
export async function triggerScan(directoryId?: number): Promise<APIResponse<{
  directories_scanned?: number;
  new_files_found?: number;
  files_parsed?: number;
  tasks_created?: number;
  directory?: string;
}>> {
  const res = await client.post('/watcher/scan', { directory_id: directoryId || null });
  return res.data;
}

/** 获取扫描历史 */
export async function getScanHistory(limit: number = 50, status?: string): Promise<APIResponse<ScanLog[]>> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (status) params.append('status', status);
  const res = await client.get(`/watcher/history?${params}`);
  return res.data;
}

/** 获取监控状态 */
export async function getWatcherStatus(): Promise<APIResponse<WatcherStatus>> {
  const res = await client.get('/watcher/status');
  return res.data;
}

/** 配置监控服务 */
export async function configureWatcher(
  enabled: boolean,
  intervalSeconds: number = 300
): Promise<APIResponse<WatcherStatus>> {
  const res = await client.post('/watcher/config', { enabled, interval_seconds: intervalSeconds });
  return res.data;
}

// ===== 解析反馈 API =====

/** 提交解析反馈 */
export async function createFeedback(data: FeedbackCreateRequest): Promise<APIResponse<ParseFeedback>> {
  const res = await client.post('/feedback', data);
  return res.data;
}

/** 获取反馈列表 */
export async function listFeedback(
  feedbackType?: string,
  limit: number = 50
): Promise<APIResponse<ParseFeedback[]>> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (feedbackType) params.append('feedback_type', feedbackType);
  const res = await client.get(`/feedback?${params}`);
  return res.data;
}

/** 删除反馈 */
export async function deleteFeedback(id: number): Promise<APIResponse<null>> {
  const res = await client.delete(`/feedback/${id}`);
  return res.data;
}
