import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  UserSquare,
  BarChart3,
  GraduationCap,
  BookOpen,
  LogOut,
  X,
  Database,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const Sidebar = ({ isOpen, setIsOpen, onOpenPdfModal }) => {
  const { logout } = useAuth();

  const navItems = [
    { path: '/overview', label: 'Ringkasan', icon: <LayoutDashboard size={19} className="shrink-0" /> },
    { path: '/priority', label: 'Prioritas Jemaat', icon: <Users size={19} className="shrink-0" /> },
    { path: '/member', label: 'Detail Jemaat', icon: <UserSquare size={19} className="shrink-0" /> },
    { path: '/models', label: 'Informasi Model', icon: <BarChart3 size={19} className="shrink-0" /> },
    { path: '/admin', label: 'Kelola Data & Model', icon: <Database size={19} className="shrink-0" /> },
    { path: '/about', label: 'Tentang', icon: <GraduationCap size={19} className="shrink-0" /> },
  ];

  const handleNavClick = () => {
    if (typeof window !== 'undefined' && window.innerWidth < 1024) {
      setIsOpen(false);
    }
  };

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setIsOpen(false)}
        />
      )}

      <div
        className={`bg-gradient-to-b from-primary to-secondary flex flex-col h-full transition-all duration-300 ease-in-out overflow-hidden z-50 fixed lg:relative ${
          isOpen ? 'w-64 translate-x-0' : 'w-0 -translate-x-full lg:translate-x-0 lg:w-0'
        }`}
      >
        <div className="px-5 py-5 border-b border-white/10 flex flex-col items-center relative w-64 shrink-0">
          <button
            className="absolute top-4 right-4 text-white/70 hover:text-white lg:hidden"
            onClick={() => setIsOpen(false)}
          >
            <X size={20} />
          </button>

          <div className="bg-white p-2 rounded-xl mb-3">
            <img src="/logo.jpg" alt="GKB Logo" className="w-24 h-auto object-contain" />
          </div>
          <h2 className="text-lg font-bold text-white text-center">Dasbor GKB</h2>
        </div>

        <nav className="flex-1 px-3.5 py-3 space-y-1 overflow-y-auto no-scrollbar w-64">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={handleNavClick}
              className={({ isActive }) =>
                `flex items-center space-x-3 px-3.5 py-2.5 rounded-lg text-[14px] whitespace-nowrap transition-all duration-200 ${
                  isActive
                    ? 'bg-white text-primary font-semibold shadow-md shadow-black/10'
                    : 'text-white/85 hover:bg-white/10 hover:text-white'
                }`
              }
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="px-3.5 py-3 border-t border-white/10 w-64 space-y-1 shrink-0">
          <button
            onClick={() => {
              handleNavClick();
              if (onOpenPdfModal) onOpenPdfModal();
            }}
            className="flex items-center space-x-3 px-3.5 py-2.5 rounded-lg text-[14px] whitespace-nowrap transition-all duration-200 text-white/90 hover:bg-white/10 hover:text-white w-full font-medium text-left"
            title="Buka Buku Panduan Pengguna (PDF)"
          >
            <BookOpen size={19} className="shrink-0" />
            <span>Buku Panduan</span>
          </button>

          <button
            onClick={() => {
              handleNavClick();
              logout();
            }}
            className="flex items-center space-x-3 px-3.5 py-2.5 rounded-lg text-[14px] whitespace-nowrap transition-colors text-white/90 hover:bg-black/20 hover:text-white w-full font-medium"
          >
            <LogOut size={19} className="shrink-0" />
            <span>Keluar</span>
          </button>
        </div>
      </div>
    </>
  );
};

export default Sidebar;
