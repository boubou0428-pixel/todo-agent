/** 应用布局组件：顶部栏 + 内容区 */

import Box from '@mui/material/Box';
import AppBar from '@mui/material/AppBar';
import Toolbar from '@mui/material/Toolbar';
import Typography from '@mui/material/Typography';
import Select from '@mui/material/Select';
import MenuItem from '@mui/material/MenuItem';
import FormControl from '@mui/material/FormControl';
import Tabs from '@mui/material/Tabs';
import Tab from '@mui/material/Tab';

import QuickInput from './QuickInput';
import { useApp } from '../contexts/AppContext';

interface LayoutProps {
  currentTab: number;
  onTabChange: (tab: number) => void;
  children: React.ReactNode;
}

/** 应用布局 */
export default function Layout({ currentTab, onTabChange, children }: LayoutProps) {
  const { members, currentMember, setCurrentMember, refreshTasks } = useApp();

  return (
    <Box sx={{ minHeight: '100vh', backgroundColor: '#f5f5f5' }}>
      {/* 顶部栏 */}
      <AppBar position="sticky" sx={{ backgroundColor: '#fff', color: '#333', boxShadow: 2 }}>
        <Toolbar sx={{ gap: 2 }}>
          <Typography variant="h6" fontWeight={700} sx={{ mr: 2, color: '#3b82f6' }}>
            📋 待办 Agent
          </Typography>

          {/* 快速录入框 */}
          <Box sx={{ flex: 1, maxWidth: 500 }}>
            <QuickInput onRefresh={refreshTasks} />
          </Box>

          {/* 成员切换器：选择"我是谁"，记住选择 */}
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <Select
              value={currentMember}
              onChange={(e) => setCurrentMember(e.target.value)}
              displayEmpty
              sx={{ backgroundColor: '#f5f5f5', borderRadius: 1 }}
            >
              <MenuItem value="">全部成员</MenuItem>
              {members.map((member) => (
                <MenuItem key={member.id} value={member.name}>
                  🧑 {member.name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Toolbar>

        {/* Tab 导航 */}
        <Tabs
          value={currentTab}
          onChange={(_, val) => onTabChange(val)}
          sx={{ backgroundColor: '#fff', px: 2 }}
        >
          <Tab label="📝 我的待办" />
          <Tab label="👥 团队看板" />
          <Tab label="📄 会议纪要" />
          <Tab label="🔍 自动监控" />
          <Tab label="💬 反馈" />
        </Tabs>
      </AppBar>

      {/* 内容区 */}
      <Box sx={{ p: 3, maxWidth: 1400, mx: 'auto' }}>
        {children}
      </Box>
    </Box>
  );
}
