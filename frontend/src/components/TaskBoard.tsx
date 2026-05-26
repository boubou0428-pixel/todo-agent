/** 团队看板组件：按人分列，每列内按状态分段，支持隐藏/新增成员与新增任务 */

import { useState, useMemo } from 'react';
import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import Chip from '@mui/material/Chip';
import Grid from '@mui/material/Grid';
import Paper from '@mui/material/Paper';
import IconButton from '@mui/material/IconButton';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import TextField from '@mui/material/TextField';
import CloseIcon from '@mui/icons-material/Close';
import AddIcon from '@mui/icons-material/Add';
import PersonAddIcon from '@mui/icons-material/PersonAdd';

import type { Task } from '../types';
import TaskForm from './TaskForm';
import { isOverdue } from '../utils/date';
import { TASK_STATUS_CONFIG } from '../utils/constants';
import { useApp } from '../contexts/AppContext';
import { createMember } from '../api/members';

/** 团队看板 */
export default function TaskBoard() {
  const { tasks, members, refreshTasks, refreshMembers } = useApp();
  const [editTask, setEditTask] = useState<Task | null>(null);
  const [formOpen, setFormOpen] = useState(false);

  // ---- 新增状态：隐藏成员、新增成员对话框、新增任务预填负责人 ----
  const [hiddenMembers, setHiddenMembers] = useState<Set<string>>(new Set());
  const [addMemberOpen, setAddMemberOpen] = useState(false);
  const [newMemberName, setNewMemberName] = useState('');
  const [newMemberLoading, setNewMemberLoading] = useState(false);
  const [newTaskAssignee, setNewTaskAssignee] = useState<string>('');

  // 按成员分组（过滤掉隐藏的成员）
  const groupedByMember = useMemo(() => {
    const groups: Record<string, Task[]> = {};

    // 初始化所有未隐藏的成员
    for (const member of members) {
      if (!hiddenMembers.has(member.name)) {
        groups[member.name] = [];
      }
    }

    // 分配任务
    for (const task of tasks) {
      if (task.status === 'done') continue; // 看板不显示已完成
      const assignee = task.assignee || '未分配';
      // 如果该负责人被隐藏，也不显示其任务
      if (hiddenMembers.has(assignee)) continue;
      if (!groups[assignee]) {
        groups[assignee] = [];
      }
      groups[assignee].push(task);
    }

    return groups;
  }, [tasks, members, hiddenMembers]);

  // 按状态排序
  const statusOrder = ['in_progress', 'todo', 'idea'];

  const handleEdit = (task: Task) => {
    setEditTask(task);
    setFormOpen(true);
  };

  // ---- 隐藏成员 ----
  const handleHideMember = (memberName: string) => {
    setHiddenMembers((prev) => {
      const next = new Set(prev);
      next.add(memberName);
      return next;
    });
  };

  // ---- 新增成员 ----
  const handleOpenAddMember = () => {
    setNewMemberName('');
    setAddMemberOpen(true);
  };

  const handleCloseAddMember = () => {
    setAddMemberOpen(false);
    setNewMemberName('');
  };

  const handleSubmitAddMember = async () => {
    const name = newMemberName.trim();
    if (!name) return;
    setNewMemberLoading(true);
    try {
      await createMember({ name });
      await refreshMembers();
      handleCloseAddMember();
    } catch (err) {
      console.error('创建成员失败:', err);
    } finally {
      setNewMemberLoading(false);
    }
  };

  // ---- 新增任务（预填负责人） ----
  const handleOpenNewTask = (assignee: string) => {
    setNewTaskAssignee(assignee);
    setEditTask(null);
    setFormOpen(true);
  };

  const handleFormClose = () => {
    setFormOpen(false);
    setEditTask(null);
    setNewTaskAssignee('');
  };

  // TaskForm 打开时的 task 对象：
  // - 编辑模式：传入原始 task
  // - 新建模式：传 null，但需要在表单中预填 assignee
  // 由于 TaskForm 的 useEffect 会在 task=null 时清空 assignee，
  // 我们传一个带有预填 assignee 的"伪 task"对象来触发预填
  const formTask = editTask !== null
    ? editTask
    : newTaskAssignee
      ? ({ assignee: newTaskAssignee } as Partial<Task>) as Task
      : null;

  return (
    <Box>
      {/* 看板顶部：标题 + 添加成员按钮 */}
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h6" fontWeight={600}>
          👥 团队看板
        </Typography>
        <Button
          variant="outlined"
          size="small"
          startIcon={<PersonAddIcon />}
          onClick={handleOpenAddMember}
        >
          添加成员
        </Button>
      </Box>

      {/* 如果有隐藏的成员，显示恢复提示 */}
      {hiddenMembers.size > 0 && (
        <Box sx={{ mb: 1, display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
          <Typography variant="caption" color="text.secondary">
            已隐藏：
          </Typography>
          {Array.from(hiddenMembers).map((name) => (
            <Chip
              key={name}
              label={name}
              size="small"
              variant="outlined"
              onDelete={() => {
                setHiddenMembers((prev) => {
                  const next = new Set(prev);
                  next.delete(name);
                  return next;
                });
              }}
              sx={{ '& .MuiChip-deleteIcon': { fontSize: 14 } }}
            />
          ))}
        </Box>
      )}

      <Grid container spacing={2}>
        {Object.entries(groupedByMember).map(([memberName, memberTasks]) => (
          <Grid item xs={12} sm={6} md={4} lg={3} key={memberName}>
            <Paper sx={{ p: 2, minHeight: 300, backgroundColor: '#fafafa', position: 'relative' }}>
              {/* 卡片标题行：成员名 + 任务数 + 隐藏按钮 */}
              <Typography variant="h6" sx={{ mb: 1.5, display: 'flex', alignItems: 'center', gap: 1, pr: 4 }}>
                👤 {memberName}
                <Chip
                  label={memberTasks.length}
                  size="small"
                  sx={{ ml: 'auto' }}
                />
              </Typography>
              {/* 隐藏成员按钮（右上角） */}
              <IconButton
                size="small"
                onClick={() => handleHideMember(memberName)}
                sx={{
                  position: 'absolute',
                  top: 4,
                  right: 4,
                  color: 'text.disabled',
                  '&:hover': { color: 'error.main' },
                }}
                title="隐藏该成员"
              >
                <CloseIcon fontSize="small" />
              </IconButton>

              {statusOrder.map((status) => {
                const statusTasks = memberTasks.filter((t) => t.status === status);
                if (statusTasks.length === 0) return null;
                const config = TASK_STATUS_CONFIG[status as keyof typeof TASK_STATUS_CONFIG];

                return (
                  <Box key={status} sx={{ mb: 1.5 }}>
                    <Typography
                      variant="caption"
                      fontWeight={600}
                      sx={{ color: config.color, display: 'block', mb: 0.5 }}
                    >
                      {config.emoji} {config.label}
                    </Typography>
                    {statusTasks.map((task) => {
                      const overdue = isOverdue(task.due_date) && task.status !== 'idea';
                      return (
                        <Box
                          key={task.id}
                          sx={{
                            mb: 0.5,
                            p: 1,
                            borderRadius: 1,
                            backgroundColor: '#fff',
                            borderLeft: overdue ? '3px solid #f44336' : '3px solid transparent',
                            cursor: 'pointer',
                            '&:hover': { boxShadow: 1 },
                          }}
                          onClick={() => handleEdit(task)}
                        >
                          <Typography variant="body2" fontWeight={500} noWrap>
                            {overdue && '⚠️ '}{task.title}
                          </Typography>
                          {task.due_date && (
                            <Typography
                              variant="caption"
                              color={overdue ? 'error' : 'text.secondary'}
                            >
                              📅 {task.due_date}
                            </Typography>
                          )}
                        </Box>
                      );
                    })}
                  </Box>
                );
              })}

              {memberTasks.length === 0 && (
                <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', py: 4 }}>
                  暂无任务
                </Typography>
              )}

              {/* 新增任务按钮（卡片底部） */}
              <Box sx={{ mt: 1, display: 'flex', justifyContent: 'center' }}>
                <IconButton
                  size="small"
                  color="primary"
                  onClick={() => handleOpenNewTask(memberName)}
                  title="为该成员新增任务"
                  sx={{
                    border: '1px dashed',
                    borderColor: 'primary.main',
                    borderRadius: 1,
                    width: '100%',
                    py: 0.5,
                  }}
                >
                  <AddIcon fontSize="small" sx={{ mr: 0.5 }} />
                  <Typography variant="caption" color="primary">
                    新增任务
                  </Typography>
                </IconButton>
              </Box>
            </Paper>
          </Grid>
        ))}
      </Grid>

      {/* 新增成员对话框 */}
      <Dialog open={addMemberOpen} onClose={handleCloseAddMember} maxWidth="xs" fullWidth>
        <DialogTitle>添加成员</DialogTitle>
        <DialogContent>
          <TextField
            label="成员姓名"
            value={newMemberName}
            onChange={(e) => setNewMemberName(e.target.value)}
            fullWidth
            autoFocus
            margin="dense"
            placeholder="请输入成员姓名"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && newMemberName.trim()) {
                handleSubmitAddMember();
              }
            }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseAddMember}>取消</Button>
          <Button
            onClick={handleSubmitAddMember}
            variant="contained"
            disabled={!newMemberName.trim() || newMemberLoading}
          >
            {newMemberLoading ? '添加中...' : '确认添加'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* 任务表单 */}
      <TaskForm
        open={formOpen}
        task={formTask}
        onClose={handleFormClose}
        onSaved={() => {
          refreshTasks();
          handleFormClose();
        }}
      />
    </Box>
  );
}
