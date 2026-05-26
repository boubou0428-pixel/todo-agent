/** 可拖拽排序的任务卡片包装器 */

import React from 'react';
import { useSortable } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import DragIndicatorIcon from '@mui/icons-material/DragIndicator';
import Box from '@mui/material/Box';

import type { Task } from '../types';
import TaskCard from './TaskCard';

interface SortableTaskCardProps {
  task: Task;
  onRefresh: () => void;
  onEdit: (task: Task) => void;
}

/** 可拖拽排序的任务卡片 */
export default function SortableTaskCard({ task, onRefresh, onEdit }: SortableTaskCardProps) {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: task.id });

  const style: React.CSSProperties = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.6 : 1,
    position: 'relative' as const,
    display: 'flex',
    alignItems: 'stretch',
    gap: 0,
  };

  return (
    <Box ref={setNodeRef} style={style}>
      {/* 拖拽手柄 */}
      <Box
        {...attributes}
        {...listeners}
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          cursor: 'grab',
          px: 0.5,
          borderRadius: '4px 0 0 4px',
          backgroundColor: isDragging ? 'action.hover' : 'transparent',
          '&:hover': {
            backgroundColor: 'action.hover',
          },
          '&:active': {
            cursor: 'grabbing',
          },
        }}
      >
        <DragIndicatorIcon sx={{ color: 'text.disabled', fontSize: 20 }} />
      </Box>
      {/* 任务卡片 */}
      <Box sx={{ flex: 1 }}>
        <TaskCard task={task} onRefresh={onRefresh} onEdit={onEdit} />
      </Box>
    </Box>
  );
}
