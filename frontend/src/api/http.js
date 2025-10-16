import axios from "axios";
// src/api/http.js

// Vercel 환경변수(Key) 이름이 혼재할 수 있어 둘 다 지원
const baseURL =
  import.meta.env.VITE_API_BASE ||        // 권장: 우리가 계속 쓰던 키
  import.meta.env.VITE_API_BASE_URL || ""; // 주석에 써둔 키 (폴백)

if (!baseURL) {
  // 배포/로컬 모두에서 베이스 URL이 비면 바로 티 나게 실패
  // (원하면 console.warn으로 낮춰도 됨)
  throw new Error("API baseURL이 비어있습니다. VITE_API_BASE 또는 VITE_API_BASE_URL을 설정하세요.");
}

export const http = axios.create({
  baseURL,
  // withCredentials: false, // 쿠키 안 쓸 거면 유지
  timeout: 15000,
});

// (선택) 공통 오류 로깅
http.interceptors.response.use(
  (res) => res,
  (err) => {
    console.error("[HTTP ERROR]", err?.response?.status, err?.config?.url, err?.response?.data);
    return Promise.reject(err);
  }
);

//실험용
console.log("BASE =", import.meta.env.VITE_API_BASE || import.meta.env.VITE_API_BASE_URL);


// export const http = axios.create({
  // baseURL: import.meta.env.VITE_API_BASE_URL,  // ✅ 환경변수 사용
  // timeout: 10000,
// });
