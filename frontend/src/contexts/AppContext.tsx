/** 全局状态管理 Context */

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import type { Task, Member } from '../types';
import { listTasks } from '../api/tasks';
import { listMembers } from '../api/members';

/** localStorage key：记住用户选择的"我是谁" */
const STORAGE_KEY_CURRENT_USER = 'todo_current_user';

interface AppState {
  /** 当前选中的成员（筛选） */
  currentMember: string;
  /** 任务列表 */
  tasks: Task[];
  /** 成员列表 */
  members: Member[];
  /** 加载状态 */
  loading: boolean;
  /** 刷新任务列表 */
  refreshTasks: () => Promise<void>;
  /** 刷新成员列表 */
  refreshMembers: () => Promise<void>;
  /** 切换当前成员 */
  setCurrentMember: (name: string) => void;
}

const AppContext = createContext<AppState | undefined>(undefined);

/** 全局状态 Provider */
export function AppProvider({ children }: { children: React.ReactNode }) {
  // 从 localStorage 恢复上次选择的成员，没有则为空（显示全部）
  const [currentMember, setCurrentMemberRaw] = useState<string>(() => {
    try {
      return localStorage.getItem(STORAGE_KEY_CURRENT_USER) || '';
    } catch {
      return '';
    }
  });
  const [tasks, setTasks] = useState<Task[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [loading, setLoading] = useState<boolean>(false);

  // 切换成员时同步到 localStorage
  const setCurrentMember = useCallback((name: string) => {
    setCurrentMemberRaw(name);
    try {
      localStorage.setItem(STORAGE_KEY_CURRENT_USER, name);
    } catch {
      // ignore
    }
  }, []);

  const refreshTasks = useCallback(async () => {
    setLoading(true);
    try {
      // 始终拉取全部任务，由前端按 currentMember 筛选
      // 这样切换成员时无需重新请求后端，响应更即时
      const res = await listTasks();
      if (res.code === 0 && res.data) {
        setTasks(res.data);
      }
    } catch (err) {
      console.error('刷新任务列表失败:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const refreshMembers = useCallback(async () => {
    try {
      const res = await listMembers();
      if (res.code === 0 && res.data) {
        setMembers(res.data);
      }
    } catch (err) {
      console.error('刷新成员列表失败:', err);
    }
  }, []);

  useEffect(() => {
    refreshMembers();
  }, [refreshMembers]);

  useEffect(() => {
    refreshTasks();
  }, []);

  // 当 currentMember 变化时不需要重新请求后端，前端筛选即可

  return (
    <AppContext.Provider
      value={{
        currentMember,
        tasks,
        members,
        loading,
        refreshTasks,
        refreshMembers,
        setCurrentMember,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

/** 使用全局状态 Hook */
export function useApp(): AppState {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within AppProvider');
  }
  return context;
}
