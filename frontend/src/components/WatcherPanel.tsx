/** 自动监控配置面板：管理监控目录、查看扫描历史、手动触发扫描 */

import { useState, useEffect, useCallback } from 'react';
import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import TextField from '@mui/material/TextField';
import Button from '@mui/material/Button';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableContainer from '@mui/material/TableContainer';
import TableHead from '@mui/material/TableHead';
import TableRow from '@mui/material/TableRow';
import Paper from '@mui/material/Paper';
import Switch from '@mui/material/Switch';
import IconButton from '@mui/material/IconButton';
import Chip from '@mui/material/Chip';
import CircularProgress from '@mui/material/CircularProgress';
import Snackbar from '@mui/material/Snackbar';
import Alert from '@mui/material/Alert';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import FormControlLabel from '@mui/material/FormControlLabel';
import Slider from '@mui/material/Slider';
import Grid from '@mui/material/Grid';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import DeleteIcon from '@mui/icons-material/Delete';
import AddIcon from '@mui/icons-material/Add';
import RefreshIcon from '@mui/icons-material/Refresh';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import StopIcon from '@mui/icons-material/Stop';
import FolderIcon from '@mui/icons-material/Folder';
import HistoryIcon from '@mui/icons-material/History';

import {
  listWatchDirectories,
  createWatchDirectory,
  updateWatchDirectory,
  deleteWatchDirectory,
  triggerScan,
  getScanHistory,
  getWatcherStatus,
  configureWatcher,
  type WatchDirectory,
  type ScanLog,
  type WatcherStatus,
} from '../api/parse';

/** 状态颜色映射 */
const STATUS_COLORS: Record<string, 'default' | 'success' | 'error' | 'warning' | 'info'> = {
  pending: 'default',
  processing: 'info',
  parsed: 'success',
  failed: 'error',
};

const STATUS_LABELS: Record<string, string> = {
  pending: '待处理',
  processing: '处理中',
  parsed: '已解析',
  failed: '失败',
};

export default function WatcherPanel() {
  // 监控目录
  const [directories, setDirectories] = useState<WatchDirectory[]>([]);
  const [newDirPath, setNewDirPath] = useState('');
  const [addingDir, setAddingDir] = useState(false);

  // 监控状态
  const [watcherStatus, setWatcherStatus] = useState<WatcherStatus>({ is_running: false, interval_seconds: 300 });
  const [toggling, setToggling] = useState(false);

  // 扫描历史
  const [scanLogs, setScanLogs] = useState<ScanLog[]>([]);
  const [showHistory, setShowHistory] = useState(false);

  // 扫描中
  const [scanning, setScanning] = useState(false);

  // 提示
  const [snackbar, setSnackbar] = useState<{ open: boolean; message: string; severity: 'success' | 'error' | 'info' }>({
    open: false, message: '', severity: 'info',
  });

  /** 加载目录列表 */
  const loadDirectories = useCallback(async () => {
    const res = await listWatchDirectories();
    if (res.code === 0 && res.data) setDirectories(res.data);
  }, []);

  /** 加载监控状态 */
  const loadStatus = useCallback(async () => {
    const res = await getWatcherStatus();
    if (res.code === 0 && res.data) setWatcherStatus(res.data);
  }, []);

  /** 加载扫描历史 */
  const loadHistory = useCallback(async () => {
    const res = await getScanHistory(50);
    if (res.code === 0 && res.data) setScanLogs(res.data);
  }, []);

  useEffect(() => {
    loadDirectories();
    loadStatus();
  }, [loadDirectories, loadStatus]);

  /** 添加监控目录 */
  const handleAddDirectory = async () => {
    if (!newDirPath.trim()) return;
    setAddingDir(true);
    try {
      // 统一路径分隔符：把反斜杠换成正斜杠，避免 JSON 转义问题
      const normalizedPath = newDirPath.trim().replace(/\\/g, '/');
      const res = await createWatchDirectory(normalizedPath);
      if (res.code === 0) {
        setSnackbar({ open: true, message: '监控目录添加成功', severity: 'success' });
        setNewDirPath('');
        await loadDirectories();
      } else {
        setSnackbar({ open: true, message: res.message || '添加失败', severity: 'error' });
      }
    } catch (err: any) {
      console.error('添加目录失败:', err);
      const msg = err?.response?.data?.detail || err?.response?.data?.message || err?.message || '添加请求失败';
      setSnackbar({ open: true, message: msg, severity: 'error' });
    } finally {
      setAddingDir(false);
    }
  };

  /** 删除监控目录 */
  const handleDelete = async (id: number) => {
    try {
      await deleteWatchDirectory(id);
      setSnackbar({ open: true, message: '已删除', severity: 'success' });
      await loadDirectories();
    } catch {
      setSnackbar({ open: true, message: '删除失败', severity: 'error' });
    }
  };

  /** 切换目录启用状态 */
  const handleToggleEnabled = async (dir: WatchDirectory) => {
    try {
      await updateWatchDirectory(dir.id, { enabled: !dir.enabled });
      await loadDirectories();
    } catch {
      setSnackbar({ open: true, message: '更新失败', severity: 'error' });
    }
  };

  /** 切换自动解析 */
  const handleToggleAutoParse = async (dir: WatchDirectory) => {
    try {
      await updateWatchDirectory(dir.id, { auto_parse: !dir.auto_parse });
      await loadDirectories();
    } catch {
      setSnackbar({ open: true, message: '更新失败', severity: 'error' });
    }
  };

  /** 启停监控 */
  const handleToggleWatcher = async () => {
    setToggling(true);
    try {
      const res = await configureWatcher(!watcherStatus.is_running, watcherStatus.interval_seconds);
      if (res.code === 0 && res.data) {
        setWatcherStatus(res.data);
        setSnackbar({
          open: true,
          message: res.data.is_running ? '自动监控已启动' : '自动监控已停止',
          severity: 'success',
        });
      }
    } catch {
      setSnackbar({ open: true, message: '操作失败', severity: 'error' });
    } finally {
      setToggling(false);
    }
  };

  /** 手动触发扫描 */
  const handleScan = async (dirId?: number) => {
    setScanning(true);
    try {
      const res = await triggerScan(dirId);
      if (res.code === 0 && res.data) {
        const d = res.data;
        const msg = d.directory
          ? `扫描 "${d.directory}" 完成，发现 ${d.new_files_found} 个新文件，创建 ${d.tasks_created} 条任务`
          : `扫描完成：${d.new_files_found} 个新文件，${d.files_parsed} 个已解析，${d.tasks_created} 条任务已创建`;
        setSnackbar({ open: true, message: msg, severity: 'success' });
        await loadDirectories();
      } else {
        setSnackbar({ open: true, message: res.message || '扫描失败', severity: 'error' });
      }
    } catch {
      setSnackbar({ open: true, message: '扫描请求失败', severity: 'error' });
    } finally {
      setScanning(false);
    }
  };

  /** 查看扫描历史 */
  const handleShowHistory = async () => {
    if (!showHistory) {
      await loadHistory();
    }
    setShowHistory(!showHistory);
  };

  return (
    <Box>
      {/* 监控状态卡片 */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={4}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                {watcherStatus.is_running ? (
                  <Chip label="监控运行中" color="success" size="small" />
                ) : (
                  <Chip label="监控已停止" color="default" size="small" />
                )}
                <Typography variant="body2" color="text.secondary">
                  间隔 {watcherStatus.interval_seconds} 秒
                </Typography>
              </Box>
            </Grid>
            <Grid item xs={12} md={4}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Typography variant="body2">扫描间隔:</Typography>
                <Slider
                  value={watcherStatus.interval_seconds}
                  onChange={(_, v) => setWatcherStatus(s => ({ ...s, interval_seconds: v as number }))}
                  onChangeCommitted={async (_, v) => {
                    if (watcherStatus.is_running) {
                      await configureWatcher(true, v as number);
                    }
                  }}
                  min={60}
                  max={3600}
                  step={60}
                  valueLabelDisplay="auto"
                  valueLabelFormat={(v) => `${Math.floor(v / 60)} 分钟`}
                  sx={{ width: 200 }}
                  disabled={!watcherStatus.is_running}
                />
              </Box>
            </Grid>
            <Grid item xs={12} md={4} sx={{ textAlign: 'right' }}>
              <Button
                variant={watcherStatus.is_running ? 'outlined' : 'contained'}
                color={watcherStatus.is_running ? 'error' : 'success'}
                onClick={handleToggleWatcher}
                disabled={toggling}
                startIcon={toggling ? <CircularProgress size={16} /> : watcherStatus.is_running ? <StopIcon /> : <PlayArrowIcon />}
                sx={{ mr: 1 }}
              >
                {watcherStatus.is_running ? '停止监控' : '启动监控'}
              </Button>
              <Button
                variant="outlined"
                onClick={() => handleScan()}
                disabled={scanning}
                startIcon={scanning ? <CircularProgress size={16} /> : <RefreshIcon />}
              >
                立即扫描
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* 监控目录管理 */}
      <Typography variant="h6" sx={{ mb: 1 }}>
        📂 监控目录
      </Typography>

      <Box sx={{ display: 'flex', gap: 1, mb: 2 }}>
        <TextField
          size="small"
          fullWidth
          value={newDirPath}
          onChange={(e) => setNewDirPath(e.target.value)}
          placeholder="输入要监控的文件夹路径，如 D:\会议录音"
          onKeyPress={(e) => e.key === 'Enter' && handleAddDirectory()}
        />
        <Button
          variant="contained"
          onClick={handleAddDirectory}
          disabled={!newDirPath.trim() || addingDir}
          startIcon={<AddIcon />}
          sx={{ minWidth: 120 }}
        >
          添加
        </Button>
      </Box>

      {directories.length > 0 ? (
        <TableContainer component={Paper} sx={{ mb: 3 }}>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>目录路径</TableCell>
                <TableCell sx={{ width: 80 }}>启用</TableCell>
                <TableCell sx={{ width: 80 }}>自动解析</TableCell>
                <TableCell sx={{ width: 130 }}>上次扫描</TableCell>
                <TableCell sx={{ width: 80 }}>操作</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {directories.map((dir) => (
                <TableRow key={dir.id}>
                  <TableCell>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                      <FolderIcon fontSize="small" color="action" />
                      <Typography variant="body2" noWrap>{dir.path}</Typography>
                    </Box>
                  </TableCell>
                  <TableCell>
                    <Switch size="small" checked={dir.enabled} onChange={() => handleToggleEnabled(dir)} />
                  </TableCell>
                  <TableCell>
                    <Switch size="small" checked={dir.auto_parse} onChange={() => handleToggleAutoParse(dir)} />
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2" color="text.secondary">
                      {dir.last_scanned_at
                        ? new Date(dir.last_scanned_at).toLocaleString('zh-CN')
                        : '—'}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Box sx={{ display: 'flex', gap: 0.5 }}>
                      <IconButton size="small" onClick={() => handleScan(dir.id)} disabled={scanning} title="扫描此目录">
                        <RefreshIcon fontSize="small" />
                      </IconButton>
                      <IconButton size="small" color="error" onClick={() => handleDelete(dir.id)} title="删除">
                        <DeleteIcon fontSize="small" />
                      </IconButton>
                    </Box>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      ) : (
        <Paper sx={{ p: 3, textAlign: 'center', mb: 3, backgroundColor: '#fafafa' }}>
          <Typography variant="body2" color="text.secondary">
            暂无监控目录，添加一个文件夹路径开始自动监控
          </Typography>
        </Paper>
      )}

      {/* 扫描历史 */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
        <Typography variant="h6">
          📋 扫描历史
        </Typography>
        <Button size="small" startIcon={<HistoryIcon />} onClick={handleShowHistory}>
          {showHistory ? '收起' : '展开'}
        </Button>
      </Box>

      {showHistory && (
        scanLogs.length > 0 ? (
          <TableContainer component={Paper}>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>文件名</TableCell>
                  <TableCell sx={{ width: 60 }}>类型</TableCell>
                  <TableCell sx={{ width: 80 }}>大小</TableCell>
                  <TableCell sx={{ width: 80 }}>状态</TableCell>
                  <TableCell sx={{ width: 60 }}>任务数</TableCell>
                  <TableCell sx={{ width: 130 }}>处理时间</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {scanLogs.map((log) => (
                  <TableRow key={log.id}>
                    <TableCell>
                      <Typography variant="body2" noWrap sx={{ maxWidth: 300 }}>
                        {log.filename}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={log.file_type === 'audio' ? '🎵 录音' : '📝 文本'}
                        size="small"
                        variant="outlined"
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {log.file_size_mb != null ? `${log.file_size_mb} MB` : '—'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={STATUS_LABELS[log.status] || log.status}
                        color={STATUS_COLORS[log.status]}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" fontWeight={log.tasks_count > 0 ? 'bold' : 'normal'}>
                        {log.tasks_count}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" color="text.secondary">
                        {log.processed_at
                          ? new Date(log.processed_at).toLocaleString('zh-CN')
                          : '—'}
                      </Typography>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        ) : (
          <Paper sx={{ p: 3, textAlign: 'center', backgroundColor: '#fafafa' }}>
            <Typography variant="body2" color="text.secondary">
              暂无扫描记录，添加监控目录并扫描后历史将在此显示
            </Typography>
          </Paper>
        )
      )}

      <Snackbar
        open={snackbar.open}
        autoHideDuration={4000}
        onClose={() => setSnackbar(s => ({ ...s, open: false }))}
      >
        <Alert severity={snackbar.severity} onClose={() => setSnackbar(s => ({ ...s, open: false }))}>
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
}
