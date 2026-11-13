import axios from 'axios';

const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || (import.meta.env.PROD ? '/api' : 'http://localhost:8000/api'),
    withCredentials: true
});

export const login = async (email, password) => {
    const response = await api.post('/auth/login', { email, password });
    return response.data;
};

export const getMe = async () => {
    const response = await api.get('/auth/me');
    return response.data;
};

export const logout = async () => {
    const response = await api.post('/auth/logout');
    return response.data;
};

export const getHealth = async () => {
    const response = await api.get('/health');
    return response.data;
};

export const getMembers = async (params = {}) => {
    const response = await api.get('/members', {
        params: { ...params, _t: Date.now() },
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    });
    return response.data;
};

export const getMemberDetail = async (nomor, sheetUrl = null) => {
    const params = { _t: Date.now() };
    if (sheetUrl) {
        params.sheet_url = sheetUrl;
    }
    const response = await api.get(`/members/${nomor}`, { params });
    return response.data;
};

export const getMemberShap = async (nomor) => {
    const response = await api.get(`/members/${nomor}/shap`);
    return response.data;
};

export const getModels = async () => {
    const response = await api.get('/models');
    return response.data;
};

export const getGlobalShap = async () => {
    const response = await api.get('/shap/global');
    return response.data;
};

export const getStats = async () => {
    const response = await api.get('/stats');
    return response.data;
};

export const getKunjungan = async (sheetUrl = null) => {
    const params = { _t: Date.now() };
    if (sheetUrl) {
        params.sheet_url = sheetUrl;
    }
    const response = await api.get('/kunjungan', {
        params,
        headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
    });
    return response.data;
};

export default api;
