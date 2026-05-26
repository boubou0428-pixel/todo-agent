/** 任务卡片组件 */

import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import CardActions from '@mui/material/CardActions';
import Typography from '@mui/material/Typography';
import IconButton from '@mui/material/IconButton';
import DeleteIcon from '@mui/icons-material/Delete';
import EditIcon from '@mui/icons-material/Edit';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import Tooltip from '@mui/material/Tooltip';
import Box from '@mui/material/Box';

import type { Task, TaskStatus } from '../types';
import StatusChip from './StatusChip';
import { PRIORITY_CONFIG, VALID_TRANSITIONS } from '../utils/constants';
import { formatDate, isOverdue } from '../utils/date';
import { patchTaskStatus, deleteTask } from '../api/tasks';

interface TaskCardProps {
  task: Task;
  onRefresh: () => void;
  onEdit: (task: Task) => void;
}

/** 单个任务卡片 */
export default function TaskCard({ task, onRefresh, onEdit }: TaskCardProps) {
  const priorityConfig = PRIORITY_CONFIG[task.priority];
  const overdue = isOverdue(task.due_date) && task.status !== 'done' && task.status !== 'idea';

  /** 状态流转 */
  const handleTransition = async (newStatus: TaskStatus) => {
    try {
      await patchTaskStatus(task.id, newStatus);
      onRefresh();
    } catch (err) {
      console.error('状态更新失败:', err);
    }
  };

  /** 删除任务 */
  const handleDelete = async () => {
    try {
      await deleteTask(task.id);
      onRefresh();
    } catch (err) {
      console.error('删除失败:', err);
    }
  };

  return (
    <Card
      sx={{
        mb: 1.5,
        borderLeft: `4px solid ${priorityConfig.color}`,
        border: overdue ? '2px solid #f44336' : undefined,
        borderRadius: 2,
        boxShadow: overdue ? '0 0 8px rgba(244,67,54,0.3)' : 1,
      }}
    >
      <CardContent sx={{ pb: 0.5 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 0.5 }}>
          <Typography variant="subtitle1" fontWeight={600} sx={{ flex: 1, mr: 1 }}>
            {overdue && '⚠️ '}{task.title}
          </Typography>
          <StatusChip status={task.status} />
        </Box>
        {task.description && (
          <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
            {task.description}
          </Typography>
        )}
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center', mt: 0.5 }}>
          {task.assignee && (
            <Typography variant="caption" color="text.secondary">
              👤 {task.assignee}
            </Typography>
          )}
          {task.due_date && (
            <Typography
              variant="caption"
              color={overdue ? 'error' : 'text.secondary'}
              fontWeight={overdue ? 700 : 400}
            >
              📅 {formatDate(task.due_date)}
            </Typography>
          )}
          <Typography variant="caption" color="text.secondary">
            {priorityConfig.emoji} {priorityConfig.label}
          </Typography>
        </Box>
      </CardContent>
      <CardActions sx={{ pt: 0, justifyContent: 'flex-end' }}>
        {/* 状态流转按钮 */}
        {VALID_TRANSITIONS[task.status]?.map((nextStatus) => (
          <Tooltip key={nextStatus} title={`转为 ${nextStatus === 'todo' ? '待办' : nextStatus === 'in_progress' ? '进行中' : nextStatus === 'done' ? '已完成' : '想法'}`}>
            <IconButton size="small" onClick={() => handleTransition(nextStatus as TaskStatus)}>
              <ArrowForwardIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        ))}
        <IconButton size="small" onClick={() => onEdit(task)}>
          <EditIcon fontSize="small" />
        </IconButton>
        <IconButton size="small" onClick={handleDelete} color="error">
          <DeleteIcon fontSize="small" />
        </IconButton>
      </CardActions>
    </Card>
  );
}
