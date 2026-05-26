/** 我的待办页面：四分组视图 + 拖拽排序 */

import { useState, useMemo, useCallback } from 'react';
import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import Collapse from '@mui/material/Collapse';
import IconButton from '@mui/material/IconButton';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import ExpandLessIcon from '@mui/icons-material/ExpandLess';
import Fab from '@mui/material/Fab';
import AddIcon from '@mui/icons-material/Add';
import {
  DndContext,
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
} from '@dnd-kit/core';
import {
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';

import type { Task } from '../types';
import SortableTaskCard from './SortableTaskCard';
import TaskCard from './TaskCard';
import TaskForm from './TaskForm';
import IdeaPool from './IdeaPool';
import { isDueToday, isDueThisWeek, isOverdue } from '../utils/date';
import { reorderTasks } from '../api/tasks';
import { useApp } from '../contexts/AppContext';

/** 任务分组 */
interface TaskGroup {
  key: string;
  label: string;
  emoji: string;
  color: string;
  tasks: Task[];
}

/** 我的待办页面 */
export default function MyTasks() {
  const { tasks, currentMember, refreshTasks } = useApp();
  const [editTask, setEditTask] = useState<Task | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});

  // 筛选当前成员的任务
  const myTasks = useMemo(() => {
    if (!currentMember) {
      return tasks;
    }
    return tasks.filter((t) => t.assignee === currentMember);
  }, [tasks, currentMember]);

  // 分组（按 sort_order 排序已在后端完成）
  const groups = useMemo(() => {
    const ideas: Task[] = [];
    const today: Task[] = [];
    const thisWeek: Task[] = [];
    const later: Task[] = [];

    for (const task of myTasks) {
      if (task.status === 'idea') {
        ideas.push(task);
      } else if (task.status === 'done') {
        continue;
      } else if (isDueToday(task.due_date) || isOverdue(task.due_date)) {
        today.push(task);
      } else if (isDueThisWeek(task.due_date)) {
        thisWeek.push(task);
      } else {
        later.push(task);
      }
    }

    return [
      { key: 'today', label: '今日到期', emoji: '🔴', color: '#f44336', tasks: today },
      { key: 'thisWeek', label: '本周', emoji: '🟡', color: '#ff9800', tasks: thisWeek },
      { key: 'later', label: '稍后', emoji: '🟢', color: '#4caf50', tasks: later },
      { key: 'ideaPool', label: '想法池', emoji: '💡', color: '#9e9e9e', tasks: ideas },
    ];
  }, [myTasks]);

  // DnD sensors
  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 5 },
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  /** 拖拽结束：计算新排序并持久化 */
  const handleDragEnd = useCallback(async (event: DragEndEvent, groupTasks: Task[]) => {
    const { active, over } = event;
    if (!over || active.id === over.id) return;

    const oldIndex = groupTasks.findIndex((t) => t.id === active.id);
    const newIndex = groupTasks.findIndex((t) => t.id === over.id);
    if (oldIndex === -1 || newIndex === -1) return;

    // 本地重排
    const reordered = [...groupTasks];
    const [moved] = reordered.splice(oldIndex, 1);
    reordered.splice(newIndex, 0, moved);

    // 生成新的 sort_order（步长10，方便后续插入）
    const items = reordered.map((t, i) => ({
      id: t.id,
      sort_order: (i + 1) * 10,
    }));

    try {
      await reorderTasks(items);
      refreshTasks();
    } catch (err) {
      console.error('排序保存失败:', err);
      refreshTasks(); // 回滚视图
    }
  }, [refreshTasks]);

  const toggleGroup = (key: string) => {
    setCollapsed((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleEdit = (task: Task) => {
    setEditTask(task);
    setFormOpen(true);
  };

  const handleCreate = () => {
    setEditTask(null);
    setFormOpen(true);
  };

  return (
    <Box sx={{ position: 'relative', minHeight: '60vh' }}>
      {groups.map((group) => {
        if (group.key === 'ideaPool') {
          return (
            <IdeaPool
              key={group.key}
              ideas={group.tasks}
              onRefresh={refreshTasks}
              onEdit={handleEdit}
            />
          );
        }

        return (
          <Box key={group.key} sx={{ mb: 2 }}>
            <Box
              sx={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                cursor: 'pointer',
                py: 1,
                borderBottom: `2px solid ${group.color}30`,
              }}
              onClick={() => toggleGroup(group.key)}
            >
              <Typography variant="h6" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                {group.emoji} {group.label}
                <Typography component="span" variant="body2" color="text.secondary">
                  ({group.tasks.length})
                </Typography>
              </Typography>
              <IconButton size="small">
                {collapsed[group.key] ? <ExpandMoreIcon /> : <ExpandLessIcon />}
              </IconButton>
            </Box>
            <Collapse in={!collapsed[group.key]}>
              {group.tasks.length === 0 ? (
                <Typography variant="body2" color="text.secondary" sx={{ py: 2, textAlign: 'center' }}>
                  暂无任务
                </Typography>
              ) : (
                <DndContext
                  sensors={sensors}
                  collisionDetection={closestCenter}
                  onDragEnd={(event) => handleDragEnd(event, group.tasks)}
                >
                  <SortableContext
                    items={group.tasks.map((t) => t.id)}
                    strategy={verticalListSortingStrategy}
                  >
                    {group.tasks.map((task) => (
                      <SortableTaskCard
                        key={task.id}
                        task={task}
                        onRefresh={refreshTasks}
                        onEdit={handleEdit}
                      />
                    ))}
                  </SortableContext>
                </DndContext>
              )}
            </Collapse>
          </Box>
        );
      })}

      {/* 新建按钮 */}
      <Fab
        color="primary"
        sx={{ position: 'fixed', bottom: 24, right: 24 }}
        onClick={handleCreate}
      >
        <AddIcon />
      </Fab>

      {/* 任务表单 */}
      <TaskForm
        open={formOpen}
        task={editTask}
        onClose={() => setFormOpen(false)}
        onSaved={refreshTasks}
      />
    </Box>
  );
}
