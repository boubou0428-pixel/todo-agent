/** 想法池组件 */

import { useState } from 'react';
import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import TextField from '@mui/material/TextField';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import Collapse from '@mui/material/Collapse';
import IconButton from '@mui/material/IconButton';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import ExpandLessIcon from '@mui/icons-material/ExpandLess';

import { patchTaskStatus, updateTask } from '../api/tasks';
import type { Task } from '../types';
import TaskCard from './TaskCard';

interface IdeaPoolProps {
  ideas: Task[];
  onRefresh: () => void;
  onEdit: (task: Task) => void;
}

/** 想法池：显示所有 idea 状态的任务，可升级为 todo */
export default function IdeaPool({ ideas, onRefresh, onEdit }: IdeaPoolProps) {
  const [expanded, setExpanded] = useState(true);
  const [upgradeDialog, setUpgradeDialog] = useState<{ open: boolean; task: Task | null }>({
    open: false,
    task: null,
  });
  const [dueDate, setDueDate] = useState('');

  const handleUpgrade = async () => {
    if (!upgradeDialog.task || !dueDate) return;
    try {
      // 先更新截止日期
      await updateTask(upgradeDialog.task.id, { due_date: dueDate });
      // 再更新状态为 todo
      await patchTaskStatus(upgradeDialog.task.id, 'todo');
      setUpgradeDialog({ open: false, task: null });
      setDueDate('');
      onRefresh();
    } catch (err) {
      console.error('升级失败:', err);
    }
  };

  return (
    <Box>
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          cursor: 'pointer',
          py: 1,
        }}
        onClick={() => setExpanded(!expanded)}
      >
        <Typography variant="h6" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          💡 想法池
          <Typography component="span" variant="body2" color="text.secondary">
            ({ideas.length})
          </Typography>
        </Typography>
        <IconButton size="small">
          {expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
        </IconButton>
      </Box>
      <Collapse in={expanded}>
        {ideas.length === 0 ? (
          <Typography variant="body2" color="text.secondary" sx={{ py: 2, textAlign: 'center' }}>
            暂无想法
          </Typography>
        ) : (
          ideas.map((task) => (
            <Box key={task.id} sx={{ position: 'relative' }}>
              <TaskCard
                task={task}
                onRefresh={onRefresh}
                onEdit={onEdit}
              />
              <Button
                size="small"
                variant="outlined"
                sx={{ position: 'absolute', top: 8, right: 60, fontSize: '0.7rem' }}
                onClick={(e) => {
                  e.stopPropagation();
                  setUpgradeDialog({ open: true, task });
                }}
              >
                升级为待办
              </Button>
            </Box>
          ))
        )}
      </Collapse>

      {/* 升级对话框 */}
      <Dialog
        open={upgradeDialog.open}
        onClose={() => setUpgradeDialog({ open: false, task: null })}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>升级为待办</DialogTitle>
        <DialogContent>
          <Typography variant="body2" sx={{ mb: 2 }}>
            将「{upgradeDialog.task?.title}」升级为待办任务，需要设定截止日期：
          </Typography>
          <TextField
            label="截止日期"
            type="date"
            value={dueDate}
            onChange={(e) => setDueDate(e.target.value)}
            fullWidth
            InputLabelProps={{ shrink: true }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setUpgradeDialog({ open: false, task: null })}>取消</Button>
          <Button onClick={handleUpgrade} variant="contained" disabled={!dueDate}>
            确认升级
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
