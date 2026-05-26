/** 状态标签芯片组件 */

import Chip from '@mui/material/Chip';
import type { TaskStatus } from '../types';
import { TASK_STATUS_CONFIG } from '../utils/constants';

interface StatusChipProps {
  status: TaskStatus;
  onClick?: () => void;
}

/** 状态标签 */
export default function StatusChip({ status, onClick }: StatusChipProps) {
  const config = TASK_STATUS_CONFIG[status];
  return (
    <Chip
      label={`${config.emoji} ${config.label}`}
      size="small"
      onClick={onClick}
      sx={{
        backgroundColor: `${config.color}20`,
        color: config.color,
        fontWeight: 600,
        cursor: onClick ? 'pointer' : 'default',
        '&:hover': onClick
          ? {
              backgroundColor: `${config.color}30`,
            }
          : {},
      }}
    />
  );
}
