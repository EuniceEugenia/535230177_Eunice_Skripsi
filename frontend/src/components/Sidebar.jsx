import React from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Users, UserSquare, BarChart3, GraduationCap, BookOpen, LogOut, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const Sidebar = ({ isOpen, setIsOpen, onOpenPdfModal }) => {
  const { logout } = useAuth();
  
  const navItems = [
    { path: '/overview', label: 'Ringkasan', icon: <LayoutDashboard size={20} /> },
    { path: '/priority', label: 'Prioritas Jemaat', icon: <Users size={20} /> },
    { path: '/member', label: 'Detail Jemaat', icon: <UserSquare size={20} /> },
    { path: '/models', label: 'Informasi Model', icon: <BarChart3 size={20} /> },
    { path: '/about', label: 'Tentang', icon: <GraduationCap size={20} /> },
  ];

  const handleNavClick = () => {
    if (typeof window !== 'undefined' && window.innerWidth < 1024) {
      setIsOpen(false);
    }
  };

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setIsOpen(false)}
        />
      )}
      
      {/* Sidebar */}
      <div 
        className={`bg-gradient-to-b from-primary to-secondary flex flex-col h-full transition-all duration-300 ease-in-out overflow-hidden z-50 fixed lg:relative ${
          isOpen ? 'w-64 translate-x-0' : 'w-0 -translate-x-full lg:translate-x-0 lg:w-0'
        }`}
      >
        <div className="p-6 border-b border-white/10 flex flex-col items-center relative w-64">
          {/* Close button for mobile */}
          <button 
            className="absolute top-4 right-4 text-white/70 hover:text-white lg:hidden"
            onClick={() => setIsOpen(false)}
          >
            <X size={20} />
          </button>
          
          <div className="bg-white p-2 rounded-xl mb-4">
            <img src="/logo.jpg" alt="GKB Logo" className="w-28 h-auto object-contain" />
          </div>
          <h2 className="text-xl font-bold text-white text-center">Dasbor GKB</h2>
        </div>
        
        <nav className="flex-1 p-4 space-y-2 overflow-y-auto w-64">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={handleNavClick}
              className={({ isActive }) =>
                `flex items-center space-x-3 px-4 py-3 rounded-lg transition-all duration-200 ${
                  isActive
                    ? 'bg-white text-primary font-medium shadow-md shadow-black/10'
                    : 'text-white/80 hover:bg-white/10 hover:text-white'
                }`
              }
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
        
        <div className="p-4 border-t border-white/10 w-64 space-y-1.5">
          <button
            onClick={() => {
              handleNavClick();
              if (onOpenPdfModal) onOpenPdfModal();
            }}
            className="flex items-center space-x-3 px-4 py-3 rounded-lg transition-all duration-200 text-white/90 hover:bg-white/10 hover:text-white w-full font-medium text-left"
            title="Buka Buku Panduan Pengguna (PDF)"
          >
            <BookOpen size={20} />
            <span>Buku Panduan</span>
          </button>

          <button
            onClick={() => {
              handleNavClick();
              logout();
            }}
            className="flex items-center space-x-3 px-4 py-3 rounded-lg transition-colors text-white/90 hover:bg-black/20 hover:text-white w-full font-medium"
          >
            <LogOut size={20} />
            <span>Keluar</span>
          </button>
        </div>
      </div>
    </>
  );
};

export default Sidebar;
