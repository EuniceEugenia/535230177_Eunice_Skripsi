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

const DashboardLayout = () => {
  return (
    <div className="flex h-screen bg-bg">
      <Sidebar />
      <div className="flex-1 overflow-auto p-8">
        <Outlet />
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
