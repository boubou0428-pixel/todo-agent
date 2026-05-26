/** 搜索栏组件 */

import { useState } from 'react';
import Paper from '@mui/material/Paper';
import InputBase from '@mui/material/InputBase';
import IconButton from '@mui/material/IconButton';
import SearchIcon from '@mui/icons-material/Search';
import ClearIcon from '@mui/icons-material/Clear';

interface SearchBarProps {
  onSearch: (keyword: string) => void;
  placeholder?: string;
}

/** 搜索输入框 */
export default function SearchBar({ onSearch, placeholder = '搜索任务...' }: SearchBarProps) {
  const [value, setValue] = useState('');

  const handleClear = () => {
    setValue('');
    onSearch('');
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      onSearch(value);
    }
  };

  return (
    <Paper
      sx={{
        display: 'flex',
        alignItems: 'center',
        px: 1.5,
        py: 0.5,
        borderRadius: 2,
        boxShadow: 1,
      }}
    >
      <IconButton size="small" onClick={() => onSearch(value)}>
        <SearchIcon fontSize="small" />
      </IconButton>
      <InputBase
        sx={{ ml: 1, flex: 1, fontSize: '0.875rem' }}
        placeholder={placeholder}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
      />
      {value && (
        <IconButton size="small" onClick={handleClear}>
          <ClearIcon fontSize="small" />
        </IconButton>
      )}
    </Paper>
  );
}
