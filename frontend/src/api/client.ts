import axios from 'axios';

/** 后端 API 基础地址：生产环境从构建变量读取，开发环境走 Vite 代理 */
const baseURL = import.meta.env.VITE_API_URL ? `${import.meta.env.VITE_API_URL}/api` : '/api';

/** Axios 实例，统一配置基础 URL 和响应拦截 */
const client = axios.create({
  baseURL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 响应拦截器：解包 APIResponse + 友好错误提示
client.interceptors.response.use(
  (response) => response,
  (error) => {
    // 网络错误（后端不可用）→ 给出明确提示
    if (!error.response) {
      error.friendlyMessage = '无法连接后端服务，请确认后端已启动（uvicorn app.main:app --port 8000）';
    } else if (error.response.status === 500) {
      error.friendlyMessage = '后端服务内部错误，请查看后端日志';
    } else if (error.code === 'ECONNABORTED') {
      error.friendlyMessage = '请求超时，LLM 调用可能较慢，请稍后重试';
    }
    console.error('API 请求失败:', error.friendlyMessage || error.message);
    return Promise.reject(error);
  }
);

export default client;
