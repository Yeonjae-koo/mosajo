// src/api/mosajo.js
import { http } from "./http";

/**
 * Mosajo API 클라이언트
 * - 백엔드 엔드포인트:
 *   - GET /api/themes
 *   - GET /api/themes/{code}/rankings
 *   - GET /api/search?q=&limit=&offset=
 *   - GET /api/stocks/{stock_id}/detail
 *   - GET /api/stocks/{stock_id}/rank_in_section
 *   - GET /api/stocks/{stock_id}/per_stats
 *   - GET /health/db
 *
 * 참고:
 *  - rankings(code)에서 code는 AI | SEMI | ROBOT | BIO | ENERGY | ALL
 *  - http의 baseURL은 ./http.js에서 .env (VITE_API_BASE_URL)로 설정 권장
 */
export const api = {
  /** 테마 목록 */
  themes: () =>
    http.get("/api/themes").then((r) => r.data),

  /** 테마별 랭킹 (code: AI|SEMI|ROBOT|BIO|ENERGY|ALL) */
  rankings: (code, limit = 10) =>
    http
      .get(`/api/themes/${code}/rankings`, { params: { limit } })
      .then((r) => r.data),

  /** 종목 검색 */
  search: (q, limit = 10, offset = 0) =>
    http
      .get("/api/search", { params: { q, limit, offset } })
      .then((r) => r.data),

  /** 종목 상세 */
  stockDetail: (stockId) =>
    http.get(`/api/stocks/${stockId}/detail`).then((r) => r.data),

  /** 업계(섹션) 내 랭킹 */
  stockRankInSection: (stockId, config) =>
    http
      .get(`/api/stocks/${stockId}/rank_in_section`, { ...(config || {}) })
      .then((r) => r.data),

  /** PER 통계(정규분포 파라미터 등) */
  stockPerStats: (stockId, config) =>
    http
      .get(`/api/stocks/${stockId}/per_stats`, { ...(config || {}) })
      .then((r) => r.data),

  /** DB 헬스체크 */
  healthDb: () =>
    http.get("/health/db").then((r) => r.data),
};
