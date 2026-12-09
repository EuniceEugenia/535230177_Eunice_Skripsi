import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Outlet } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Sidebar from './components/Sidebar';
import PdfViewerModal from './components/PdfViewerModal';
import { PageSkeleton } from './components/skeleton';

import { Menu } from 'lucide-react';

const Overview = lazy(() => import('./pages/Overview'));
const PriorityJemaat = lazy(() => import('./pages/PriorityJemaat'));
const MemberDetail = lazy(() => import('./pages/MemberDetail'));
const ModelInfo = lazy(() => import('./pages/ModelInfo'));
const AdminDataManagement = lazy(() => import('./pages/AdminDataManagement'));
const About = lazy(() => import('./pages/About'));
const Login = lazy(() => import('./pages/Login'));
const NotFound = lazy(() => import('./pages/NotFound'));

const DashboardLayout = () => {
  const [isPdfModalOpen, setIsPdfModalOpen] = React.useState(false);
  const [isSidebarOpen, setIsSidebarOpen] = React.useState(() => {
    if (typeof window !== 'undefined') {
      return window.innerWidth >= 1024;
    }
    return true;
  });

  React.useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth < 1024) {
        setIsSidebarOpen(false);
      } else {
        setIsSidebarOpen(true);
      }
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  return (
    <div className="flex h-screen w-full bg-bg overflow-hidden">
      <Sidebar
        isOpen={isSidebarOpen}
        setIsOpen={setIsSidebarOpen}
        onOpenPdfModal={() => setIsPdfModalOpen(true)}
      />
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <header className="h-16 bg-white border-b border-gray-200 flex items-center px-4 shrink-0 shadow-sm z-10">
          <button
            onClick={() => setIsSidebarOpen(!isSidebarOpen)}
            className="p-2 rounded-lg hover:bg-gray-100 text-gray-600 transition-colors"
            aria-label="Toggle navigation menu"
          >
            <Menu size={24} />
          </button>
        </header>
        <main id="main-scroll-container" className="flex-1 overflow-auto p-4 sm:p-6 lg:p-8 flex flex-col">
          <div className="flex-1">
            <Suspense fallback={<PageSkeleton />}>
              <Outlet context={{ openPdfModal: () => setIsPdfModalOpen(true) }} />
            </Suspense>
          </div>
          <p className="mt-8 px-1 text-xs leading-relaxed text-gray-400 text-center">
            <span className="font-semibold text-gray-500">Catatan:</span> Probabilitas dan hasil pada dashboard ini merupakan prediksi model yang
            dapat mengandung kekeliruan (termasuk potensi perbedaan urutan antarmodel). <br />
            Nilai prediksi ini menunjukkan perkiraan risiko penurunan keaktifan, bukan tingkat kerajinan, sehingga sebaiknya
            digunakan sebagai informasi pendukung dalam pelayanan dan bukan keputusan mutlak.
          </p>
        </main>
      </div>

      <PdfViewerModal
        isOpen={isPdfModalOpen}
        onClose={() => setIsPdfModalOpen(false)}
      />
    </div>
  );
};

function App() {
  return (
    <AuthProvider>
      <Router>
        <Suspense fallback={<PageSkeleton />}>
          <Routes>
            <Route path="/login" element={<Login />} />

            <Route element={<ProtectedRoute />}>
              <Route element={<DashboardLayout />}>
                <Route path="/" element={<Overview />} />
                <Route path="/overview" element={<Overview />} />
                <Route path="/priority" element={<PriorityJemaat />} />
                <Route path="/member" element={<MemberDetail />} />
                <Route path="/models" element={<ModelInfo />} />
                <Route path="/admin" element={<AdminDataManagement />} />
                <Route path="/about" element={<About />} />
                <Route path="/tentang" element={<About />} />
                <Route path="*" element={<NotFound />} />
              </Route>
            </Route>
          </Routes>
        </Suspense>
      </Router>
    </AuthProvider>
  );
}

export default App;
