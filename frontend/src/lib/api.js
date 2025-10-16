// frontend/src/lib/api.js
export const API_BASE = import.meta.env.VITE_API_BASE;

// 공통 GET 헬퍼
export async function apiGet(path, params) {
  const url = new URL(`${API_BASE}${path}`);
  if (params && typeof params === "object") {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, v);
    });
  }
  const res = await fetch(url.toString());
  if (!res.ok) throw new Error(`GET ${path} → HTTP ${res.status}`);
  return res.json();
}

// 개별 엔드포인트 래퍼들
export const getRoot          = () => apiGet("/");                     // 확인용
export const getDbHealth      = () => apiGet("/health/db");            // 확인용(네 정의)
export const getThemes        = () => apiGet("/api/themes");           // 메인 화면
export const getThemeRankings = (code) => apiGet(`/api/themes/${code}/rankings`);
export const search           = (q) => apiGet("/api/search", { q });   // ?q=... 가정
export const getStockDetail   = (stock_id) => apiGet(`/api/stocks/${stock_id}/detail`);
export const getRankInSection = (stock_id) => apiGet(`/api/stocks/${stock_id}/rank_in_section`);
export const getPerStats      = (stock_id) => apiGet(`/api/stocks/${stock_id}/per_stats`);
