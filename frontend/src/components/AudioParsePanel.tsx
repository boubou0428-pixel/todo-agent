/** 录音解析面板：扫描本地文件夹 / 上传录音 → ASR 转文字 → AI 解析生成待办 */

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
import IconButton from '@mui/material/IconButton';
import Accordion from '@mui/material/Accordion';
import AccordionSummary from '@mui/material/AccordionSummary';
import AccordionDetails from '@mui/material/AccordionDetails';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import UploadFileIcon from '@mui/icons-material/UploadFile';
import FolderOpenIcon from '@mui/icons-material/FolderOpen';

import type { ParsedTaskItem, TaskPriority } from '../types';
import {
  scanAudioDirectory,
  parseAudio,
  uploadAndParseAudio,
  confirmTasks,
  type AudioFileInfo,
} from '../api/parse';
import { PRIORITY_CONFIG } from '../utils/constants';

/** 录音解析面板 */
export default function AudioParsePanel() {
  // 扫描状态
  const [directory, setDirectory] = useState('');
  const [audioFiles, setAudioFiles] = useState<AudioFileInfo[]>([]);
  const [scanning, setScanning] = useState(false);

  // 解析状态
  const [selectedFile, setSelectedFile] = useState<AudioFileInfo | null>(null);
  const [transcript, setTranscript] = useState('');
  const [parsedTasks, setParsedTasks] = useState<ParsedTaskItem[]>([]);
  const [parsing, setParsing] = useState(false);
  const [confirming, setConfirming] = useState(false);

  // 上传状态
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // 提示
  const [snackbar, setSnackbar] = useState<{
    open: boolean;
    message: string;
    severity: 'success' | 'error' | 'info';
  }>({ open: false, message: '', severity: 'info' });

  /** 扫描文件夹 */
  const handleScan = async () => {
    if (!directory.trim()) return;
    setScanning(true);
    setAudioFiles([]);
    setSelectedFile(null);
    setTranscript('');
    setParsedTasks([]);
    try {
      const res = await scanAudioDirectory(directory.trim());
      if (res.code === 0 && res.data) {
        setAudioFiles(res.data);
        if (res.data.length === 0) {
          setSnackbar({ open: true, message: '该目录下未发现音频文件', severity: 'info' });
        }
      } else {
        setSnackbar({ open: true, message: res.message || '扫描失败', severity: 'error' });
      }
    } catch {
      setSnackbar({ open: true, message: '扫描请求失败', severity: 'error' });
    } finally {
      setScanning(false);
    }
  };

  /** 选择并解析音频文件 */
  const handleSelectAndParse = async (file: AudioFileInfo) => {
    setSelectedFile(file);
    setParsing(true);
    setTranscript('');
    setParsedTasks([]);
    try {
      const res = await parseAudio(file.filepath);
      if (res.code === 0 && res.data) {
        setTranscript(res.data.transcript);
        setParsedTasks(res.data.tasks);
        if (res.data.tasks.length === 0) {
          setSnackbar({ open: true, message: '转写成功但未提取到任务', severity: 'info' });
        } else {
          setSnackbar({
            open: true,
            message: `转写成功，提取到 ${res.data.tasks.length} 个任务`,
            severity: 'success',
          });
        }
      } else {
        setSnackbar({ open: true, message: res.message || '解析失败', severity: 'error' });
      }
    } catch {
      setSnackbar({ open: true, message: '解析请求失败', severity: 'error' });
    } finally {
      setParsing(false);
    }
  };

  /** 上传音频文件并解析 */
  const handleUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    // 检查格式
    const ext = file.name.split('.').pop()?.toLowerCase();
    const supported = ['mp3', 'wav', 'm4a', 'aac', 'amr', 'flac', 'ogg', 'wma'];
    if (!ext || !supported.includes(ext)) {
      setSnackbar({ open: true, message: `不支持的格式: .${ext}`, severity: 'error' });
      return;
    }

    // 检查文件大小（base64 编码后不能超过 6MB，原始文件应 < 4MB）
    const MAX_SIZE_MB = 4.0;
    const fileSizeMB = file.size / 1024 / 1024;
    if (fileSizeMB > MAX_SIZE_MB) {
      setSnackbar({
        open: true,
        message: `文件过大（${fileSizeMB.toFixed(1)}MB），上传限制 ${MAX_SIZE_MB}MB。大文件请使用左侧「扫描本地文件夹」功能直接解析`,
        severity: 'warning',
      });
      // 重置 input
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }

    setUploading(true);
    setTranscript('');
    setParsedTasks([]);
    setSelectedFile({ filename: file.name, filepath: '', size_mb: +(file.size / 1024 / 1024).toFixed(2), modified: '' });
    try {
      const res = await uploadAndParseAudio(file);
      if (res.code === 0 && res.data) {
        setTranscript(res.data.transcript);
        setParsedTasks(res.data.tasks);
        if (res.data.tasks.length === 0) {
          setSnackbar({ open: true, message: '转写成功但未提取到任务', severity: 'info' });
        } else {
          setSnackbar({
            open: true,
            message: `转写成功，提取到 ${res.data.tasks.length} 个任务`,
            severity: 'success',
          });
        }
      } else {
        setSnackbar({ open: true, message: res.message || '解析失败', severity: 'error' });
      }
    } catch {
      setSnackbar({ open: true, message: '上传解析失败', severity: 'error' });
    } finally {
      setUploading(false);
      // 重置 input
      if (fileInputRef.current) fileInputRef.current.value = '';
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
      const res = await confirmTasks(parsedTasks, 'meeting');
      if (res.code === 0) {
        setSnackbar({ open: true, message: `成功入库 ${parsedTasks.length} 条任务`, severity: 'success' });
        setParsedTasks([]);
        setTranscript('');
        setSelectedFile(null);
      } else {
        setSnackbar({ open: true, message: res.message || '入库失败', severity: 'error' });
      }
    } catch {
      setSnackbar({ open: true, message: '入库请求失败', severity: 'error' });
    } finally {
      setConfirming(false);
    }
  };

  return (
    <Box>
      {/* 两种输入方式：扫描本地文件夹 / 上传文件 */}
      <Grid container spacing={2} sx={{ mb: 3 }}>
        {/* 方式一：扫描本地文件夹 */}
        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 'bold' }}>
              📂 扫描本地文件夹
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, mb: 2 }}>
              <TextField
                size="small"
                fullWidth
                value={directory}
                onChange={(e) => setDirectory(e.target.value)}
                placeholder="输入本地文件夹路径，如 D:\录音文件"
                onKeyPress={(e) => e.key === 'Enter' && handleScan()}
              />
              <Button
                variant="contained"
                onClick={handleScan}
                disabled={!directory.trim() || scanning}
                startIcon={scanning ? <CircularProgress size={16} /> : <FolderOpenIcon />}
                sx={{ minWidth: 120 }}
              >
                {scanning ? '扫描中...' : '扫描'}
              </Button>
            </Box>

            {/* 音频文件列表 */}
            {audioFiles.length > 0 && (
              <TableContainer sx={{ maxHeight: 300 }}>
                <Table size="small" stickyHeader>
                  <TableHead>
                    <TableRow>
                      <TableCell>文件名</TableCell>
                      <TableCell sx={{ width: 80 }}>大小</TableCell>
                      <TableCell sx={{ width: 140 }}>修改时间</TableCell>
                      <TableCell sx={{ width: 80 }}>操作</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {audioFiles.map((file, index) => (
                      <TableRow
                        key={index}
                        hover
                        selected={selectedFile?.filepath === file.filepath}
                        sx={{ cursor: 'pointer' }}
                      >
                        <TableCell>
                          <Typography variant="body2" noWrap sx={{ maxWidth: 300 }}>
                            {file.filename}
                          </Typography>
                        </TableCell>
                        <TableCell>{file.size_mb} MB</TableCell>
                        <TableCell>
                          <Typography variant="body2">{file.modified}</Typography>
                        </TableCell>
                        <TableCell>
                          <IconButton
                            size="small"
                            color="primary"
                            onClick={() => handleSelectAndParse(file)}
                            disabled={parsing}
                            title="解析此录音"
                          >
                            {parsing && selectedFile?.filepath === file.filepath ? (
                              <CircularProgress size={18} />
                            ) : (
                              <PlayArrowIcon />
                            )}
                          </IconButton>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
          </Paper>
        </Grid>

        {/* 方式二：上传文件 */}
        <Grid item xs={12} md={5}>
          <Paper
            sx={{
              p: 2,
              height: '100%',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              border: '2px dashed',
              borderColor: 'divider',
              minHeight: 180,
              cursor: 'pointer',
              transition: 'border-color 0.2s',
              '&:hover': { borderColor: 'primary.main' },
            }}
            onClick={() => fileInputRef.current?.click()}
          >
            {uploading ? (
              <>
                <CircularProgress sx={{ mb: 1 }} />
                <Typography variant="body2" color="text.secondary">
                  上传并解析中...
                </Typography>
              </>
            ) : (
              <>
                <UploadFileIcon sx={{ fontSize: 48, color: 'text.secondary', mb: 1 }} />
                <Typography variant="body1" color="text.secondary">
                  点击上传录音文件
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  支持 MP3 / WAV / M4A / AAC / AMR（限 4MB 以内）
                </Typography>
                <Typography variant="caption" color="warning.main" sx={{ mt: 0.5, display: 'block' }}>
                  大文件请用左侧「扫描本地文件夹」直接解析
                </Typography>
              </>
            )}
            <input
              ref={fileInputRef}
              type="file"
              hidden
              accept=".mp3,.wav,.m4a,.aac,.amr,.flac,.ogg,.wma"
              onChange={handleUpload}
            />
          </Paper>
        </Grid>
      </Grid>

      {/* 解析进度 */}
      {parsing && (
        <Box sx={{ textAlign: 'center', py: 4 }}>
          <CircularProgress size={48} sx={{ mb: 2 }} />
          <Typography variant="body1" color="text.secondary">
            {selectedFile ? `正在解析: ${selectedFile.filename}` : '解析中...'}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            语音转文字 + AI 提取任务，可能需要 1-3 分钟
          </Typography>
        </Box>
      )}

      {/* 转写文本 + 解析结果 */}
      {transcript && !parsing && (
        <Box sx={{ mt: 2 }}>
          {/* 转写原文（可折叠） */}
          <Accordion defaultExpanded={false} sx={{ mb: 2 }}>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Typography variant="subtitle2">
                📝 转写原文（{transcript.length} 字）
              </Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Paper sx={{ p: 2, backgroundColor: '#f5f5f5', maxHeight: 300, overflow: 'auto' }}>
                <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
                  {transcript}
                </Typography>
              </Paper>
            </AccordionDetails>
          </Accordion>

          {/* 解析出的任务 */}
          {parsedTasks.length > 0 ? (
            <>
              <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 'bold' }}>
                📋 提取到的任务（{parsedTasks.length} 条）
              </Typography>
              <TableContainer component={Paper} sx={{ maxHeight: 400 }}>
                <Table size="small" stickyHeader>
                  <TableHead>
                    <TableRow>
                      <TableCell sx={{ minWidth: 150 }}>标题</TableCell>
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
          ) : (
            <Paper sx={{ p: 3, textAlign: 'center', backgroundColor: '#fafafa' }}>
              <Typography variant="body2" color="text.secondary">
                转写成功但未提取到任务，可能是录音内容中没有明确的待办事项
              </Typography>
            </Paper>
          )}
        </Box>
      )}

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
