import React from 'react';
import { Link } from 'react-router-dom';
import { Home, AlertCircle } from 'lucide-react';

const NotFound = () => {
  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center text-center p-6">
      <div className="w-16 h-16 bg-purple-50 text-primary rounded-2xl flex items-center justify-center mb-4 border border-purple-100 shadow-sm">
        <AlertCircle size={32} />
      </div>
      <h1 className="text-3xl font-bold text-gray-900 mb-2">Halaman Tidak Ditemukan</h1>
      <p className="text-gray-500 max-w-md mb-6 text-sm">
        Halaman atau alamat yang Anda tuju tidak ditemukan atau telah dipindahkan.
      </p>
      <Link
        to="/"
        className="inline-flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-primary to-secondary text-white rounded-xl font-semibold shadow-sm hover:opacity-90 transition-opacity text-sm"
      >
        <Home size={18} />
        <span>Kembali ke Ringkasan</span>
      </Link>
    </div>
  );
};

export default NotFound;

