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

export const getMetadata = async () => {
    const response = await api.get('/metadata', {
        params: { _t: Date.now() },
        headers: { 'Cache-Control': 'no-cache' }
    });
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
    const response = await api.get('/models', {
        params: { _t: Date.now() }
    });
    return response.data;
};

export const getGlobalShap = async () => {
    const response = await api.get('/shap/global', {
        params: { _t: Date.now() }
    });
    return response.data;
};

export const getStats = async () => {
    const response = await api.get('/stats', {
        params: { _t: Date.now() }
    });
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

export const predictSingleMember = async (payload) => {
    const response = await api.post('/predict/single', payload);
    return response.data;
};

// --- ADMIN DATA MANAGEMENT & RETRAINING ---
export const getAdminStatus = async () => {
    const response = await api.get('/admin/status', {
        params: { _t: Date.now() }
    });
    return response.data;
};

export const downloadAdminTemplate = async (format = 'xlsx') => {
    const response = await api.get('/admin/template', {
        params: { format },
        responseType: 'blob'
    });
    const ext = format === 'csv' ? 'csv' : 'xlsx';
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `Template_Dataset_GKB_11Fitur.${ext}`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
};

export const validateAdminDataset = async (formData) => {
    const response = await api.post('/admin/validate-dataset', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
};

export const retrainModels = async (formData) => {
    const response = await api.post('/admin/retrain', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 180000
    });
    return response.data;
};

export const rollbackModels = async (backupId = 'baseline_skripsi') => {
    const response = await api.post('/admin/rollback', { backup_id: backupId });
    return response.data;
};

export default api;
