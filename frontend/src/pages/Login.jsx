import React, { useState } from 'react';
import { useNavigate, Navigate } from 'react-router-dom';
import { Eye, EyeOff, LogIn, Info } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const Login = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isForgotModalOpen, setIsForgotModalOpen] = useState(false);
  
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  
  const { user, login } = useAuth();
  const navigate = useNavigate();

  // Redirect if already logged in
  if (user) {
    return <Navigate to="/" replace />;
  }

  const validate = () => {
    if (!email) {
      setError('Email wajib diisi.');
      return false;
    }
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email)) {
      setError('Masukkan alamat email yang valid.');
      return false;
    }
    if (!password) {
      setError('Kata sandi wajib diisi.');
      return false;
    }
    return true;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setLoading(true);
    setError('');

    try {
      await login(email, password);
      navigate('/');
    } catch (err) {
      if (err.response && err.response.status === 401) {
        setError('Email atau kata sandi salah.');
      } else {
        setError('Terjadi kesalahan saat menghubungi server. Silakan coba lagi.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-bg flex flex-col justify-center items-center p-4 font-sans">
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 w-full max-w-[440px] px-8 py-10">
        
        {/* Header */}
        <div className="flex flex-col items-center mb-8">
          <img src="/logo.jpg" alt="GKB Logo" className="w-16 h-auto object-contain mb-4" />
          <h1 className="text-2xl font-medium bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent text-center leading-tight mb-2">
            Dasbor Risiko Presensi<br />Gereja Kristus Bogor
          </h1>
          <p className="text-sm text-gray-500 text-center">
            Akses aman untuk pengelolaan dan pelayanan pastoral gereja.
          </p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Email */}
          <div>
            <label className="block text-xs font-bold text-gray-600 tracking-wider mb-2" htmlFor="email">
              EMAIL ATAU NAMA PENGGUNA
            </label>
            <input
              id="email"
              type="email"
              className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:outline-none focus:border-secondary focus:ring-1 focus:ring-secondary text-gray-800 bg-white"
              placeholder="Masukkan email atau nama pengguna..."
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                if (error) setError('');
              }}
            />
          </div>

          {/* Password */}
          <div>
            <div className="flex justify-between items-center mb-2">
              <label className="block text-xs font-bold text-gray-600 tracking-wider" htmlFor="password">
                KATA SANDI
              </label>
              <a href="#" className="text-xs font-bold text-secondary hover:underline" tabIndex="-1" onClick={(e) => { e.preventDefault(); setIsForgotModalOpen(true); }}>
                Lupa Kata Sandi?
              </a>
            </div>
            <div className="relative">
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:outline-none focus:border-secondary focus:ring-1 focus:ring-secondary text-gray-800 bg-white pr-12"
                placeholder="••••••••"
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (error) setError('');
                }}
              />
              <button
                type="button"
                className="absolute inset-y-0 right-0 pr-4 flex items-center text-gray-400 hover:text-gray-600 focus:outline-none"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? "Sembunyikan kata sandi" : "Tampilkan kata sandi"}
              >
                {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
              </button>
            </div>
          </div>

          {/* Error Message */}
          {error && (
            <div className="text-sm text-red-500 font-medium">
              {error}
            </div>
          )}

          {/* Submit */}
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-gradient-to-r from-primary to-secondary hover:opacity-90 text-white font-medium py-3 px-4 rounded-full transition-opacity flex justify-center items-center mt-2 disabled:opacity-70 disabled:cursor-not-allowed"
          >
            {loading ? (
              'Memverifikasi...'
            ) : (
              <>
                Masuk ke Dasbor <LogIn size={18} className="ml-2" />
              </>
            )}
          </button>
        </form>
      </div>

      {/* Footer */}
      <div className="mt-8 text-center text-xs text-gray-500 space-y-1">
        <p>© 2026 Gereja Kristus Bogor. Hak cipta dilindungi.</p>
        <p>Khusus Penggunaan Internal Majelis & Pelayan TPW.</p>
      </div>

      {/* Forgot Password Modal */}
      {isForgotModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-40 backdrop-blur-sm px-4">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-sm overflow-hidden animate-in fade-in zoom-in-95 duration-200">
            <div className="p-6">
              <div className="w-12 h-12 bg-purple-50 text-primary rounded-full flex items-center justify-center mb-4 border border-purple-100">
                <Info size={24} />
              </div>
              <h3 className="text-xl font-bold text-gray-900 mb-2">Atur Ulang Kata Sandi</h3>
              <p className="text-sm text-gray-600 leading-relaxed mb-6">
                Demi alasan keamanan data jemaat, pengaturan ulang kata sandi dilakukan secara manual. Silakan hubungi Sekretariat Gereja Kristus Bogor atau Tim Administrator IT untuk memperbarui akses akun dasbor Anda.
              </p>
              <button
                onClick={() => setIsForgotModalOpen(false)}
                className="w-full bg-gray-100 hover:bg-gray-200 text-gray-800 font-semibold py-2.5 px-4 rounded-lg transition-colors"
              >
                Mengerti
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Login;
