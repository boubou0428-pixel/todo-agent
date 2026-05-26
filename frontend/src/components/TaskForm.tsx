/** 任务表单组件（创建/编辑） */

import { useState, useEffect } from 'react';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import TextField from '@mui/material/TextField';
import MenuItem from '@mui/material/MenuItem';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';

import type { Task, TaskCreate, TaskUpdate, TaskStatus, TaskPriority } from '../types';
import { createTask, updateTask } from '../api/tasks';
import { TASK_STATUS_CONFIG, PRIORITY_CONFIG } from '../utils/constants';

interface TaskFormProps {
  open: boolean;
  task: Task | null;
  onClose: () => void;
  onSaved: () => void;
}

/** 任务创建/编辑表单 */
export default function TaskForm({ open, task, onClose, onSaved }: TaskFormProps) {
  // 只有当 task 对象包含有效 id 时才视为编辑模式
  // 支持传入仅含 assignee 的"伪 task"对象用于新建时预填负责人
  const isEdit = task !== null && task.id !== undefined;
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [assignee, setAssignee] = useState('');
  const [dueDate, setDueDate] = useState('');
  const [priority, setPriority] = useState<TaskPriority>('medium');
  const [status, setStatus] = useState<TaskStatus>('idea');

  useEffect(() => {
    if (task) {
      setTitle(task.title || '');
      setDescription(task.description || '');
      setAssignee(task.assignee || '');
      setDueDate(task.due_date || '');
      setPriority(task.priority || 'medium');
      setStatus(task.status || 'idea');
    } else {
      setTitle('');
      setDescription('');
      setAssignee('');
      setDueDate('');
      setPriority('medium');
      setStatus('idea');
    }
  }, [task, open]);

  const handleSubmit = async () => {
    if (!title.trim()) return;

    try {
      if (isEdit) {
        const data: TaskUpdate = {
          title: title.trim(),
          description: description || null,
          assignee: assignee || null,
          due_date: dueDate || null,
          priority,
          status,
        };
        await updateTask(task.id, data);
      } else {
        const data: TaskCreate = {
          title: title.trim(),
          description: description || null,
          assignee: assignee || null,
          due_date: dueDate || null,
          priority,
          status: dueDate ? status : 'idea',
          source: 'manual',
        };
        await createTask(data);
      }
      onSaved();
      onClose();
    } catch (err) {
      console.error('保存失败:', err);
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>{isEdit ? '编辑任务' : '新建任务'}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <TextField
            label="任务标题"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            fullWidth
            required
          />
          <TextField
            label="描述"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            fullWidth
            multiline
            rows={3}
          />
          <TextField
            label="负责人"
            value={assignee}
            onChange={(e) => setAssignee(e.target.value)}
            fullWidth
            placeholder="输入成员姓名"
          />
          <TextField
            label="截止日期"
            type="date"
            value={dueDate}
            onChange={(e) => setDueDate(e.target.value)}
            fullWidth
            InputLabelProps={{ shrink: true }}
          />
          <TextField
            label="优先级"
            value={priority}
            onChange={(e) => setPriority(e.target.value as TaskPriority)}
            select
            fullWidth
          >
            {Object.entries(PRIORITY_CONFIG).map(([key, cfg]) => (
              <MenuItem key={key} value={key}>
                {cfg.emoji} {cfg.label}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            label="状态"
            value={status}
            onChange={(e) => setStatus(e.target.value as TaskStatus)}
            select
            fullWidth
          >
            {Object.entries(TASK_STATUS_CONFIG).map(([key, cfg]) => (
              <MenuItem key={key} value={key}>
                {cfg.emoji} {cfg.label}
              </MenuItem>
            ))}
          </TextField>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>取消</Button>
        <Button onClick={handleSubmit} variant="contained" disabled={!title.trim()}>
          保存
        </Button>
      </DialogActions>
    </Dialog>
  );
}
