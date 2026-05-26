/** 快速录入组件 */

import { useState } from 'react';
import Paper from '@mui/material/Paper';
import InputBase from '@mui/material/InputBase';
import IconButton from '@mui/material/IconButton';
import Tooltip from '@mui/material/Tooltip';
import SendIcon from '@mui/icons-material/Send';
import LightningIcon from '@mui/icons-material/Bolt';

import { parseQuickNote, confirmTasks } from '../api/parse';
import { createTask } from '../api/tasks';
import type { ParsedTaskItem } from '../types';
import { useApp } from '../contexts/AppContext';

interface QuickInputProps {
  onRefresh: () => void;
}

/** 快速输入框：输入自然语言，AI 解析后直接创建任务 */
export default function QuickInput({ onRefresh }: QuickInputProps) {
  const [value, setValue] = useState('');
  const [loading, setLoading] = useState(false);
  const { currentMember } = useApp();

  const handleSubmit = async () => {
    if (!value.trim() || loading) return;
    setLoading(true);
    try {
      // 调用 LLM 快速解析
      const parseRes = await parseQuickNote(value.trim());
      if (parseRes.code === 0 && parseRes.data) {
        const parsed = parseRes.data;
        // 如果 AI 没有提取到负责人，则默认使用当前下拉菜单选中的人
        const assignee = parsed.assignee || currentMember || null;
        // 直接创建任务
        const status = parsed.due_date ? 'todo' : 'idea';
        await createTask({
          title: parsed.title,
          description: parsed.description || null,
          assignee,
          due_date: parsed.due_date || null,
          priority: parsed.priority || 'medium',
          status,
          source: 'quick_note',
        });
        setValue('');
        onRefresh();
      }
    } catch (err: any) {
      console.error('快速录入失败:', err?.friendlyMessage || err);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <Paper
      sx={{
        display: 'flex',
        alignItems: 'center',
        px: 2,
        py: 0.5,
        borderRadius: 3,
        boxShadow: 2,
        backgroundColor: '#fff',
      }}
    >
      <LightningIcon sx={{ color: '#ff9800', mr: 1 }} fontSize="small" />
      <InputBase
        sx={{ flex: 1, fontSize: '0.9rem' }}
        placeholder="快速录入：如「张三下周一前完成方案」"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
        disabled={loading}
      />
      <Tooltip title="AI 解析并创建任务">
        <IconButton
          size="small"
          onClick={handleSubmit}
          disabled={!value.trim() || loading}
          color="primary"
        >
          <SendIcon fontSize="small" />
        </IconButton>
      </Tooltip>
    </Paper>
  );
}
