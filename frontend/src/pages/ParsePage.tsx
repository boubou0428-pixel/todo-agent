/** 会议纪要解析页面 — 文本粘贴 / 录音解析 */

import { useState } from 'react';
import Tabs from '@mui/material/Tabs';
import Tab from '@mui/material/Tab';
import Box from '@mui/material/Box';

import ParsePanel from '../components/ParsePanel';
import AudioParsePanel from '../components/AudioParsePanel';

/** 会议纪要解析页面 */
export default function ParsePage() {
  const [tab, setTab] = useState(0);

  return (
    <Box>
      <Tabs
        value={tab}
        onChange={(_, v) => setTab(v)}
        sx={{ mb: 2 }}
      >
        <Tab label="📝 文本粘贴" />
        <Tab label="🎙️ 录音解析" />
      </Tabs>
      {tab === 0 && <ParsePanel />}
      {tab === 1 && <AudioParsePanel />}
    </Box>
  );
}
