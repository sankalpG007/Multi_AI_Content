const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');

async function request(path, { method = 'GET', body, params, timeoutMs = 60000 } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  let url = `${API_BASE}${path}`;
  if (params) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    const str = qs.toString();
    if (str) url += `?${str}`;
  }

  try {
    const res = await fetch(url, {
      method,
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
    const data = res.status === 204 ? {} : await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.message || data.detail || `HTTP ${res.status}`);
      err.status = res.status;
      err.code = data.error_code || `http_${res.status}`;
      throw err;
    }
    return data;
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error(`Request to ${path} timed out after ${Math.round(timeoutMs / 1000)}s.`);
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  getHealth: () => request('/health', { timeoutMs: 10000 }),
  getBusinesses: () => request('/businesses'),
  getChannels: (businessId) => request('/channels', { params: { business_id: businessId } }),
  listContent: ({ businessId, page = 1, pageSize = 50, language, approvalStatus } = {}) =>
    request('/content', {
      params: {
        business_id: businessId,
        page,
        page_size: pageSize,
        language,
        approval_status: approvalStatus,
      },
    }),
  getContent: (id) => request(`/content/${id}`),
  generateContent: (payload) => request('/content/generate', { method: 'POST', body: payload, timeoutMs: 90000 }),
  updateContent: (id, payload) => request(`/content/${id}`, { method: 'PATCH', body: payload }),
  deleteContent: (id, businessId) => request(`/content/${id}`, { method: 'DELETE', params: { business_id: businessId } }),
  pushToAir: (id) => request(`/content/${id}/push-to-air`, { method: 'POST' }),
  regenerateSection: (id, payload) =>
    request(`/content/${id}/regenerate-section`, { method: 'POST', body: payload, timeoutMs: 60000 }),
  generateImagePrompt: (id, payload) =>
    request(`/content/${id}/generate-image-prompt`, { method: 'POST', body: payload, timeoutMs: 60000 }),
  listCampaigns: (businessId, channelId) =>
    request('/campaigns', { params: { business_id: businessId, channel_id: channelId } }),
  runResearch: (payload) => request('/research', { method: 'POST', body: payload, timeoutMs: 90000 }),
  deleteCampaign: (id, businessId) =>
    request(`/campaigns/${id}`, { method: 'DELETE', params: { business_id: businessId } }),
  listSchedules: (businessId) => request('/schedules', { params: { business_id: businessId } }),
  createSchedule: (payload) => request('/schedules', { method: 'POST', body: payload }),
  updateSchedule: (id, payload) => request(`/schedules/${id}`, { method: 'PATCH', body: payload }),
  deleteSchedule: (id, businessId) =>
    request(`/schedules/${id}`, { method: 'DELETE', params: { business_id: businessId } }),
  getAnalyticsOverview: (businessId) => request('/analytics/overview', { params: { business_id: businessId } }),
};
