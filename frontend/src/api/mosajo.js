// src/api/mosajo.js
import { http } from "./http";

export const api = {
  rankings: (code, limit = 10) =>
    http.get(`/api/themes/${code}/rankings`, { params: { limit } }).then(r => r.data),
  themes: () => http.get("/api/themes").then(r => r.data),
  search: (q, limit = 10, offset = 0) =>
    http.get("/api/search", { params: { q, limit, offset } }).then(r => r.data),
  stockDetail: (stockId) =>
    http.get(`/api/stocks/${stockId}/detail`).then(r => r.data),
  stockBasis: (stockId, limit = 10, config) =>
  http.get(`/api/stocks/${stockId}/basis`, { params: { limit }, ...(config||{}) }).then(r => r.data),
  stockNewsLinks: (stockId, limit = 10, config) =>
    http.get(`/api/stocks/${stockId}/news_link`, { params: { limit }, ...(config||{}) }).then(r => r.data),
  stockRankInTheme: (stockId, config) =>
    http.get(`/api/stocks/${stockId}/rank_in_theme`, { ...(config || {}) }).then(r => r.data),
};
