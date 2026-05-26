/** 解析反馈面板 — 查看、提交、管理反馈 */

import { useState, useEffect, useCallback } from 'react';
import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import TextField from '@mui/material/TextField';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Chip from '@mui/material/Chip';
import IconButton from '@mui/material/IconButton';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import Snackbar from '@mui/material/Snackbar';
import Alert from '@mui/material/Alert';
import Select from '@mui/material/Select';
import MenuItem from '@mui/material/MenuItem';
import FormControl from '@mui/material/FormControl';
import InputLabel from '@mui/material/InputLabel';
import Fab from '@mui/material/Fab';
import FeedbackIcon from '@mui/icons-material/Feedback';
import AddIcon from '@mui/icons-material/Add';
import DeleteIcon from '@mui/icons-material/Delete';

import type { ParseFeedback, FeedbackCreateRequest } from '../types';
import { listFeedback, createFeedback, deleteFeedback } from '../api/parse';

/** 反馈类型配置 */
const FEEDBACK_TYPE_CONFIG: Record<string, { label: string; emoji: string; color: string }> = {
  missing: { label: '漏提取', emoji: '🫥', color: '#f44336' },
  wrong: { label: '提取错误', emoji: '❌', color: '#ff9800' },
  other: { label: '其他', emoji: '💬', color: '#9e9e9e' },
};

export default function FeedbackPanel() {
  const [feedbackList, setFeedbackList] = useState<ParseFeedback[]>([]);
  const [filterType, setFilterType] = useState<string>('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [snackbar, setSnackbar] = useState<{ open: boolean; message: string; severity: 'success' | 'error' }>({
    open: false, message: '', severity: 'success',
  });

  // 提交表单
  const [formType, setFormType] = useState<'missing' | 'wrong' | 'other'>('missing');
  const [formSourceText, setFormSourceText] = useState('');
  const [formAiResult, setFormAiResult] = useState('');
  const [formCorrection, setFormCorrection] = useState('');

  const loadFeedback = useCallback(async () => {
    try {
      const res = await listFeedback(filterType || undefined);
      if (res.code === 0 && res.data) {
        setFeedbackList(res.data);
      }
    } catch (err) {
      console.error('加载反馈列表失败:', err);
    }
  }, [filterType]);

  useEffect(() => {
    loadFeedback();
  }, [loadFeedback]);

  const handleSubmit = async () => {
    const data: FeedbackCreateRequest = {
      feedback_type: formType,
      source_text: formSourceText || null,
      ai_result: formAiResult || null,
      correction: formCorrection || null,
    };
    try {
      const res = await createFeedback(data);
      if (res.code === 0) {
        setSnackbar({ open: true, message: '反馈已提交，感谢！', severity: 'success' });
        setDialogOpen(false);
        resetForm();
        loadFeedback();
      } else {
        setSnackbar({ open: true, message: res.message || '提交失败', severity: 'error' });
      }
    } catch {
      setSnackbar({ open: true, message: '提交失败', severity: 'error' });
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await deleteFeedback(id);
      loadFeedback();
    } catch {
      // ignore
    }
  };

  const resetForm = () => {
    setFormType('missing');
    setFormSourceText('');
    setFormAiResult('');
    setFormCorrection('');
  };

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h6">
          💬 解析反馈
        </Typography>
        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <InputLabel>类型筛选</InputLabel>
            <Select
              value={filterType}
              label="类型筛选"
              onChange={(e) => setFilterType(e.target.value)}
            >
              <MenuItem value="">全部</MenuItem>
              <MenuItem value="missing">🫥 漏提取</MenuItem>
              <MenuItem value="wrong">❌ 提取错误</MenuItem>
              <MenuItem value="other">💬 其他</MenuItem>
            </Select>
          </FormControl>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => { resetForm(); setDialogOpen(true); }}
          >
            提交反馈
          </Button>
        </Box>
      </Box>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        发现 AI 解析不准？在这里反馈，帮助我们持续优化。漏提取 = 有任务没被识别到；提取错误 = 负责人/日期等字段不对。
      </Typography>

      {feedbackList.length === 0 ? (
        <Card sx={{ p: 4, textAlign: 'center', backgroundColor: '#fafafa' }}>
          <FeedbackIcon sx={{ fontSize: 48, color: 'text.disabled', mb: 1 }} />
          <Typography variant="body2" color="text.secondary">
            暂无反馈记录，点击右上角"提交反馈"开始
          </Typography>
        </Card>
      ) : (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
          {feedbackList.map((fb) => {
            const typeCfg = FEEDBACK_TYPE_CONFIG[fb.feedback_type] || FEEDBACK_TYPE_CONFIG.other;
            return (
              <Card key={fb.id} variant="outlined">
                <CardContent sx={{ pb: '12px !important' }}>
                  <Box sx={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
                    <Box sx={{ flex: 1 }}>
                      <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', mb: 0.5 }}>
                        <Chip
                          label={`${typeCfg.emoji} ${typeCfg.label}`}
                          size="small"
                          sx={{ backgroundColor: `${typeCfg.color}18`, color: typeCfg.color, fontWeight: 600 }}
                        />
                        <Typography variant="caption" color="text.secondary">
                          {fb.created_at ? new Date(fb.created_at).toLocaleString('zh-CN') : ''}
                        </Typography>
                      </Box>
                      {fb.source_text && (
                        <Typography variant="body2" sx={{ mt: 0.5, color: 'text.secondary' }}>
                          <strong>原文：</strong>{fb.source_text.length > 200 ? fb.source_text.slice(0, 200) + '...' : fb.source_text}
                        </Typography>
                      )}
                      {fb.ai_result && (
                        <Typography variant="body2" sx={{ mt: 0.5, color: 'text.secondary' }}>
                          <strong>AI 结果：</strong>{fb.ai_result.length > 150 ? fb.ai_result.slice(0, 150) + '...' : fb.ai_result}
                        </Typography>
                      )}
                      {fb.correction && (
                        <Typography variant="body2" sx={{ mt: 0.5, color: 'primary.main' }}>
                          <strong>修正：</strong>{fb.correction}
                        </Typography>
                      )}
                    </Box>
                    <IconButton size="small" onClick={() => handleDelete(fb.id)} title="删除">
                      <DeleteIcon fontSize="small" />
                    </IconButton>
                  </Box>
                </CardContent>
              </Card>
            );
          })}
        </Box>
      )}

      {/* 提交反馈对话框 */}
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>📝 提交解析反馈</DialogTitle>
        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: '16px !important' }}>
          <FormControl size="small" fullWidth>
            <InputLabel>反馈类型</InputLabel>
            <Select
              value={formType}
              label="反馈类型"
              onChange={(e) => setFormType(e.target.value as 'missing' | 'wrong' | 'other')}
            >
              <MenuItem value="missing">🫥 漏提取 — 有任务没被识别</MenuItem>
              <MenuItem value="wrong">❌ 提取错误 — 负责人/日期等不对</MenuItem>
              <MenuItem value="other">💬 其他</MenuItem>
            </Select>
          </FormControl>

          <TextField
            label="原始文本（会议纪要中的相关片段）"
            value={formSourceText}
            onChange={(e) => setFormSourceText(e.target.value)}
            multiline
            rows={3}
            placeholder="把原文中涉及这个任务的部分贴过来..."
            fullWidth
          />

          {formType === 'wrong' && (
            <TextField
              label="AI 解析结果（哪里错了）"
              value={formAiResult}
              onChange={(e) => setFormAiResult(e.target.value)}
              multiline
              rows={2}
              placeholder="AI 把负责人识别成了X，应该是Y..."
              fullWidth
            />
          )}

          <TextField
            label="正确内容 / 补充说明"
            value={formCorrection}
            onChange={(e) => setFormCorrection(e.target.value)}
            multiline
            rows={2}
            placeholder={formType === 'missing' ? '漏提取的任务：张三负责在3月15日前完成XXX' : '应该是什么...'}
            fullWidth
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>取消</Button>
          <Button
            variant="contained"
            onClick={handleSubmit}
            disabled={!formCorrection && formType !== 'other'}
          >
            提交
          </Button>
        </DialogActions>
      </Dialog>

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
