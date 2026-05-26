/** 会议纪要解析面板 — 多文件上传模式 */

import { useState, useRef } from 'react';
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
import CircularProgress from '@mui/material/CircularProgress';
import Snackbar from '@mui/material/Snackbar';
import Alert from '@mui/material/Alert';
import Grid from '@mui/material/Grid';
import Chip from '@mui/material/Chip';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import DescriptionIcon from '@mui/icons-material/Description';
import IconButton from '@mui/material/IconButton';
import CloseIcon from '@mui/icons-material/Close';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemIcon from '@mui/material/ListItemIcon';
import ListItemText from '@mui/material/ListItemText';

import type { ParsedTaskItem } from '../types';
import { uploadMeetingDoc, confirmTasks } from '../api/parse';
import { PRIORITY_CONFIG } from '../utils/constants';
import { useApp } from '../contexts/AppContext';

/** 支持的文档格式 */
const ACCEPTED_EXTENSIONS = ['.docx', '.txt', '.md'];
const ACCEPT_STRING = '.docx,.txt,.md';

export default function ParsePanel() {
  const { currentMember } = useApp();
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [parsedTasks, setParsedTasks] = useState<ParsedTaskItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [snackbar, setSnackbar] = useState<{ open: boolean; message: string; severity: 'success' | 'error' | 'warning' }>({
    open: false,
    message: '',
    severity: 'success',
  });
  const fileInputRef = useRef<HTMLInputElement>(null);

  /** 校验并添加文件到列表 */
  const addFiles = (newFiles: FileList | File[]) => {
    const valid: File[] = [];
    const rejected: string[] = [];

    Array.from(newFiles).forEach((file) => {
      const ext = '.' + file.name.split('.').pop()?.toLowerCase();
      if (ACCEPTED_EXTENSIONS.includes(ext)) {
        valid.push(file);
      } else {
        rejected.push(file.name);
      }
    });

    if (rejected.length > 0) {
      setSnackbar({
        open: true,
        message: `已跳过不支持的格式: ${rejected.join(', ')}`,
        severity: 'warning',
      });
    }

    // 去重：同名文件不重复添加
    setSelectedFiles((prev) => {
      const existingNames = new Set(prev.map((f) => f.name));
      const unique = valid.filter((f) => !existingNames.has(f.name));
      return [...prev, ...unique];
    });
    setParsedTasks([]); // 选新文件时清空旧结果
  };

  /** 选择文件（input） */
  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files;
    if (!files || files.length === 0) return;
    addFiles(files);
    // 重置 input 以便再次选择同名文件
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  /** 拖拽上传 */
  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault();
    const files = event.dataTransfer.files;
    if (!files || files.length === 0) return;
    addFiles(files);
  };

  const handleDragOver = (event: React.DragEvent) => {
    event.preventDefault();
  };

  /** 移除单个文件 */
  const removeFile = (index: number) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  /** 清空所有文件 */
  const clearFiles = () => {
    setSelectedFiles([]);
    setParsedTasks([]);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  /** 上传并解析 */
  const handleParse = async () => {
    if (selectedFiles.length === 0) return;
    setLoading(true);
    try {
      const res = await uploadMeetingDoc(selectedFiles);
      if (res.code === 0 && res.data) {
        setParsedTasks(res.data);
        if (res.data.length === 0) {
          setSnackbar({ open: true, message: '未提取到任务', severity: 'warning' });
        } else {
          setSnackbar({ open: true, message: res.message || `成功提取 ${res.data.length} 条任务`, severity: 'success' });
        }
      } else {
        setSnackbar({ open: true, message: res.message || '解析失败', severity: 'error' });
      }
    } catch (err: any) {
      console.error('文档解析失败:', err);
      const msg = err?.response?.data?.message || err?.friendlyMessage || err?.message || '文档上传解析失败';
      setSnackbar({ open: true, message: msg, severity: 'error' });
    } finally {
      setLoading(false);
    }
  };

  /** 更新解析结果中的某个字段 */
  const updateParsedTask = (index: number, field: keyof ParsedTaskItem, value: string) => {
    setParsedTasks((prev) => {
      const newTasks = [...prev];
      newTasks[index] = { ...newTasks[index], [field]: value };
      return newTasks;
    });
  };

  /** 删除某条解析结果 */
  const removeParsedTask = (index: number) => {
    setParsedTasks((prev) => prev.filter((_, i) => i !== index));
  };

  /** 确认入库 */
  const handleConfirm = async () => {
    if (parsedTasks.length === 0) return;
    setConfirming(true);
    try {
      // 对于没有负责人的任务，默认填充当前下拉菜单选中的人
      const tasksWithDefaultAssignee = parsedTasks.map((t) => ({
        ...t,
        assignee: t.assignee || currentMember || null,
      }));
      const res = await confirmTasks(tasksWithDefaultAssignee, 'meeting');
      if (res.code === 0) {
        setSnackbar({ open: true, message: `成功入库 ${parsedTasks.length} 条任务`, severity: 'success' });
        setParsedTasks([]);
        clearFiles();
      } else {
        setSnackbar({ open: true, message: res.message || '入库失败', severity: 'error' });
      }
    } catch (err) {
      setSnackbar({ open: true, message: '入库请求失败', severity: 'error' });
    } finally {
      setConfirming(false);
    }
  };

  /** 格式化文件大小 */
  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  };

  /** 总文件大小 */
  const totalSizeMB = selectedFiles.reduce((s, f) => s + f.size, 0) / (1024 * 1024);

  return (
    <Box>
      <Grid container spacing={2}>
        {/* 左侧：文档上传区 */}
        <Grid item xs={12} md={6}>
          <Typography variant="h6" sx={{ mb: 1 }}>
            📄 上传会议纪要
          </Typography>

          {/* 隐藏的 file input（多选） */}
          <input
            type="file"
            accept={ACCEPT_STRING}
            multiple
            style={{ display: 'none' }}
            ref={fileInputRef}
            onChange={handleFileSelect}
          />

          {/* 拖拽 / 点击上传区域 */}
          <Box
            onClick={() => fileInputRef.current?.click()}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            sx={{
              border: '2px dashed',
              borderColor: 'divider',
              borderRadius: 2,
              p: 3,
              textAlign: 'center',
              cursor: 'pointer',
              minHeight: selectedFiles.length > 0 ? 80 : 160,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              transition: 'border-color 0.2s, background-color 0.2s',
              '&:hover': {
                borderColor: 'primary.main',
                backgroundColor: 'action.hover',
              },
            }}
          >
            <CloudUploadIcon sx={{ fontSize: 40, color: 'text.secondary', mb: 0.5 }} />
            <Typography variant="body2" color="text.secondary">
              点击选择或拖拽文件到此处（支持多选）
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Word (.docx) / 文本 (.txt) / Markdown (.md)
            </Typography>
          </Box>

          {/* 已选文件列表 */}
          {selectedFiles.length > 0 && (
            <Box sx={{ mt: 1 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 0.5 }}>
                <Typography variant="caption" color="text.secondary">
                  已选 {selectedFiles.length} 个文件（共 {totalSizeMB < 1 ? `${(totalSizeMB * 1024).toFixed(0)} KB` : `${totalSizeMB.toFixed(1)} MB`}）
                </Typography>
                <Button size="small" color="error" onClick={clearFiles} sx={{ minWidth: 'auto', p: 0, fontSize: '0.75rem' }}>
                  清空全部
                </Button>
              </Box>
              <Paper variant="outlined" sx={{ maxHeight: 240, overflow: 'auto' }}>
                <List dense disablePadding>
                  {selectedFiles.map((file, index) => (
                    <ListItem
                      key={`${file.name}-${index}`}
                      secondaryAction={
                        <IconButton size="small" onClick={() => removeFile(index)} title="移除">
                          <CloseIcon fontSize="small" />
                        </IconButton>
                      }
                      sx={{ py: 0.5 }}
                    >
                      <ListItemIcon sx={{ minWidth: 36 }}>
                        <DescriptionIcon color="primary" sx={{ fontSize: 22 }} />
                      </ListItemIcon>
                      <ListItemText
                        primary={file.name}
                        secondary={formatFileSize(file.size)}
                        primaryTypographyProps={{ noWrap: true, variant: 'body2' }}
                        secondaryTypographyProps={{ variant: 'caption' }}
                      />
                    </ListItem>
                  ))}
                </List>
              </Paper>
            </Box>
          )}

          {/* 解析按钮 */}
          <Button
            variant="contained"
            onClick={handleParse}
            disabled={selectedFiles.length === 0 || loading}
            startIcon={loading ? <CircularProgress size={16} /> : <CloudUploadIcon />}
            fullWidth
            sx={{ mt: 2 }}
          >
            {loading ? 'AI 解析中...' : `上传并解析（${selectedFiles.length} 个文件）`}
          </Button>
        </Grid>

        {/* 右侧：解析预览表格 */}
        <Grid item xs={12} md={6}>
          <Typography variant="h6" sx={{ mb: 1 }}>
            📋 解析结果预览
          </Typography>
          {parsedTasks.length === 0 ? (
            <Paper sx={{ p: 4, textAlign: 'center', backgroundColor: '#fafafa' }}>
              <Typography variant="body2" color="text.secondary">
                解析结果将在此显示，可编辑后确认入库
              </Typography>
            </Paper>
          ) : (
            <>
              <TableContainer component={Paper} sx={{ maxHeight: 500 }}>
                <Table size="small" stickyHeader>
                  <TableHead>
                    <TableRow>
                      <TableCell sx={{ minWidth: 120 }}>标题</TableCell>
                      <TableCell sx={{ minWidth: 80 }}>负责人</TableCell>
                      <TableCell sx={{ minWidth: 100 }}>截止日期</TableCell>
                      <TableCell sx={{ minWidth: 70 }}>优先级</TableCell>
                      <TableCell sx={{ width: 50 }}>操作</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {parsedTasks.map((task, index) => (
                      <TableRow key={index}>
                        <TableCell>
                          <TextField
                            value={task.title}
                            onChange={(e) => updateParsedTask(index, 'title', e.target.value)}
                            variant="standard"
                            fullWidth
                            size="small"
                          />
                        </TableCell>
                        <TableCell>
                          <TextField
                            value={task.assignee || ''}
                            onChange={(e) => updateParsedTask(index, 'assignee', e.target.value)}
                            variant="standard"
                            fullWidth
                            size="small"
                          />
                        </TableCell>
                        <TableCell>
                          <TextField
                            value={task.due_date || ''}
                            onChange={(e) => updateParsedTask(index, 'due_date', e.target.value)}
                            variant="standard"
                            fullWidth
                            size="small"
                            placeholder="YYYY-MM-DD"
                          />
                        </TableCell>
                        <TableCell>
                          <TextField
                            value={task.priority || 'medium'}
                            onChange={(e) => updateParsedTask(index, 'priority', e.target.value)}
                            variant="standard"
                            select
                            size="small"
                          >
                            {Object.entries(PRIORITY_CONFIG).map(([key, cfg]) => (
                              <option key={key} value={key}>
                                {cfg.emoji} {cfg.label}
                              </option>
                            ))}
                          </TextField>
                        </TableCell>
                        <TableCell>
                          <Button size="small" color="error" onClick={() => removeParsedTask(index)}>
                            删除
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
              <Button
                variant="contained"
                color="success"
                onClick={handleConfirm}
                disabled={confirming || parsedTasks.length === 0}
                startIcon={confirming ? <CircularProgress size={16} /> : null}
                fullWidth
                sx={{ mt: 2 }}
              >
                {confirming ? '入库中...' : `确认入库（${parsedTasks.length} 条）`}
              </Button>
            </>
          )}
        </Grid>
      </Grid>

      <Snackbar
        open={snackbar.open}
        autoHideDuration={3000}
        onClose={() => setSnackbar((s) => ({ ...s, open: false }))}
      >
        <Alert severity={snackbar.severity} onClose={() => setSnackbar((s) => ({ ...s, open: false }))}>
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
}
