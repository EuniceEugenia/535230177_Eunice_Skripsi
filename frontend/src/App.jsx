import React from 'react';
import { BrowserRouter as Router, Routes, Route, Outlet } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Sidebar from './components/Sidebar';
import Overview from './pages/Overview';
import PriorityJemaat from './pages/PriorityJemaat';
import MemberDetail from './pages/MemberDetail';
import ModelInfo from './pages/ModelInfo';
import Login from './pages/Login';

import { Menu } from 'lucide-react';

const DashboardLayout = () => {
  const [isSidebarOpen, setIsSidebarOpen] = React.useState(true);

  return (
    <div className="flex h-screen bg-bg overflow-hidden">
      <Sidebar isOpen={isSidebarOpen} setIsOpen={setIsSidebarOpen} />
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Topbar for burger */}
        <header className="h-16 bg-white border-b border-gray-200 flex items-center px-4 shrink-0 shadow-sm z-10">
           <button 
             onClick={() => setIsSidebarOpen(!isSidebarOpen)} 
             className="p-2 rounded-lg hover:bg-gray-100 text-gray-600 transition-colors"
           >
             <Menu size={24} />
           </button>
        </header>
        <main id="main-scroll-container" className="flex-1 overflow-auto p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};

function App() {
  console.log("App rendering");
  return (
    <AuthProvider>
      <Router>
        <Routes>
          <Route path="/login" element={<Login />} />
          
          <Route element={<ProtectedRoute />}>
            <Route element={<DashboardLayout />}>
              <Route path="/" element={<Overview />} />
              <Route path="/overview" element={<Overview />} />
              <Route path="/priority" element={<PriorityJemaat />} />
              <Route path="/member" element={<MemberDetail />} />
              <Route path="/models" element={<ModelInfo />} />
            </Route>
          </Route>
        </Routes>
      </Router>
    </AuthProvider>
  );
}

export default App;
