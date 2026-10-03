import React from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Users, UserSquare, Info, LogOut } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const Sidebar = () => {
  const { logout } = useAuth();
  
  const navItems = [
    { path: '/overview', label: 'Overview', icon: <LayoutDashboard size={20} /> },
    { path: '/priority', label: 'Priority Jemaat', icon: <Users size={20} /> },
    { path: '/member', label: 'Detail Jemaat & SHAP', icon: <UserSquare size={20} /> },
    { path: '/models', label: 'Model Information', icon: <Info size={20} /> },
  ];

  return (
    <div className="w-64 bg-white border-r border-gray-200 flex flex-col h-full">
      <div className="p-6 border-b border-gray-200 flex flex-col items-center">
        <img src="/logo.jpg" alt="GKB Logo" className="w-36 h-auto object-contain mb-4" />
        <h2 className="text-xl font-bold text-primary text-center">GKB Dashboard</h2>
      </div>
      <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `flex items-center space-x-3 px-4 py-3 rounded-lg transition-colors ${
                isActive
                  ? 'bg-primary text-white font-medium'
                  : 'text-gray-600 hover:bg-purple-50 hover:text-primary'
              }`
            }
          >
            {item.icon}
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>
      <div className="p-4 border-t border-gray-200">
        <button
          onClick={logout}
          className="flex items-center space-x-3 px-4 py-3 rounded-lg transition-colors text-red-600 hover:bg-red-50 w-full font-medium"
        >
          <LogOut size={20} />
          <span>Keluar</span>
        </button>
      </div>
    </div>
  );
};

export default Sidebar;
