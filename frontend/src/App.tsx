/** App 根组件：路由 + 布局 + Provider */

import { useState } from 'react';
import { AppProvider } from './contexts/AppContext';
import Layout from './components/Layout';
import MyTasksPage from './pages/MyTasksPage';
import BoardPage from './pages/BoardPage';
import ParsePage from './pages/ParsePage';
import WatcherPage from './pages/WatcherPage';
import FeedbackPage from './pages/FeedbackPage';

/** App 组件 */
export default function App() {
  const [currentTab, setCurrentTab] = useState(0);

  const renderPage = () => {
    switch (currentTab) {
      case 0:
        return <MyTasksPage />;
      case 1:
        return <BoardPage />;
      case 2:
        return <ParsePage />;
      case 3:
        return <WatcherPage />;
      case 4:
        return <FeedbackPage />;
      default:
        return <MyTasksPage />;
    }
  };

  return (
    <AppProvider>
      <Layout currentTab={currentTab} onTabChange={setCurrentTab}>
        {renderPage()}
      </Layout>
    </AppProvider>
  );
}
