import React, { useEffect, useMemo, useState } from 'react'
import './P3Detail.css'
import logo from '../assets/logo.png'
import { api } from '../api/mosajo'

// 점수 → 추천/이모지
function getRecommendation(score) {
  if (score >= 70) return { label: '비중 확대 추천', emoji: '👍' }
  if (score >= 30) return { label: '중립 유지', emoji: '👌' }
  return { label: '비중 축소', emoji: '👎' }
}
// 점수 → 색상
function colorByScore(score) {
  if (score >= 70) return 'text-green-600'
  if (score >= 30) return 'text-yellow-600'
  return 'text-red-600'
}
// 뉴스 온도(백엔드 미제공 → 기본 neutral)
function NewsTone({ tone }) {
  const map = { positive: '🙂', neutral: '😐', negative: '🙁' }
  return <span aria-label={`뉴스온도: ${tone}`}>{map[tone] || '😐'}</span>
}

/**
 * P3Detail
 * props:
 *  - stockId?: number   ← 권장 (P1/P2에서 숫자 ID 전달)
 *  - stock?: { stock_id?, name?, code? }  ← 구버전 호환
 *  - onBack: () => void
 */
export default function P3Detail({ stockId: stockIdProp, stock, onBack }) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [detail, setDetail] = useState(null) // { name, code, score, finance, tone, themeName, themeRank, basis[], news[] }

  // 상세 로드
  useEffect(() => {
    let cancelled = false

    async function resolveAndFetchDetail() {
      setLoading(true)
      setError('')
      setDetail(null)
      try {
        // 1) stockId 우선 결정
        let stockId = stockIdProp ?? stock?.stock_id ?? stock?.id

        // 2) 없으면 code/name로 검색해서 첫 결과의 ID 사용
        if (!stockId && (stock?.code || stock?.name)) {
          const q = stock.code || stock.name
          const res = await api.search(q, 1, 0)
          stockId = res?.items?.[0]?.stock_id
        }
        if (!stockId) throw new Error('유효한 종목 ID를 찾지 못했습니다.')

        // 3) 상세/근거/뉴스/테마내랭킹 병렬 조회
        const [d, b, nl, rk] = await Promise.all([
          api.stockDetail(stockId),                              // { stock, latest_score, themes }
          api.stockBasis?.(stockId, 10) ?? api.basis?.(stockId, 10),               // { stock_id, items: [{news_id, score_id, news_reason}] }
          api.stockNewsLinks?.(stockId, 10) ?? api.newsLinks?.(stockId, 10),       // { stock_id, items: [{title, url}] }
          api.stockRankInTheme?.(stockId) ?? api.rankInTheme?.(stockId),           // { stock_id, theme_id, rank_in_theme }
        ])
        if (cancelled) return

        const base = d?.stock ?? {}
        const latest = d?.latest_score ?? {}
        const themes = d?.themes ?? []

        // basis 정리: 중복/공백 제거
        const rawBasis = Array.isArray(b?.items) ? b.items : []
        const basis = Array.from(
          new Set(
            rawBasis.map(x => (x?.news_reason ?? '').trim()).filter(Boolean)
          )
        )

        // 뉴스 링크 정리
        const news = Array.isArray(nl?.items)
          ? nl.items
              .map(x => ({ title: x?.title ?? '', url: x?.url ?? '' }))
              .filter(x => x.title || x.url)
          : []

        // 테마 내 랭킹
        const themeRank = (rk && typeof rk.rank_in_theme !== 'undefined')
          ? Number(rk.rank_in_theme)
          : null

        // 4) 화면용 정규화
        const normalized = {
          name: base.stock_name || '',
          code: String(base.stock_code || '').padStart(6, '0'),
          score: Number(latest.score_total ?? 0),
          finance: Number(latest.score_finance ?? 0),
          tone: 'neutral', // 백엔드 미제공 → 기본값
          themeName: themes[0]?.theme_name || '', // 태그는 하나만 사용
          themeRank, // ✅ 테마 내 랭킹
          basis,     // ✅ 근거 리스트
          news,      // ✅ 뉴스 링크 리스트
        }

        setDetail(normalized)
      } catch (e) {
        console.error(e)
        if (!cancelled) setError('상세 정보를 불러오지 못했습니다.')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    resolveAndFetchDetail()
    return () => { cancelled = true }
  }, [stockIdProp, stock])

  const rec = useMemo(() => getRecommendation(detail?.score ?? 0), [detail])

  return (
    <div className="app-mobile-frame h-[100dvh] bg-white flex flex-col">
      {/* 헤더 */}
      <header className="h-14 flex items-center px-4 border-b border-gray-200 bg-white/95">
        <div className="flex items-center gap-2">
          <button
            onClick={onBack}
            className="p-2 -ml-2 rounded-xl hover:bg-gray-100 active:scale-[0.98] transition"
            aria-label="뒤로"
          >
            <span className="text-lg leading-none">{'<'}</span>
          </button>
          <img src={logo} alt="Mosajo" className="w-6 h-6" />
          <span className="text-base font-semibold">Mosajo</span>
        </div>
      </header>

      <main className="flex-1 overflow-y-auto no-scrollbar bg-gray-50">
        {/* 로딩/에러 */}
        {loading && <div className="px-4 py-10 text-center text-gray-500">불러오는 중…</div>}
        {!loading && error && <div className="px-4 py-10 text-center text-red-600">{error}</div>}

        {/* 본문 */}
        {!loading && !error && detail && (
          <>
            {/* 종목 타이틀 */}
            <section className="px-4 pt-3 pb-2 bg-white border-b border-gray-100">
              <div className="flex items-start justify-between">
                <div>
                  <div className="text-xl font-semibold leading-tight">{detail.name}</div>
                  <div className="text-sm text-gray-500 leading-tight">{detail.code}</div>
                </div>
                <div className="shrink-0">
                  {detail.themeName ? (
                    <span className="inline-flex items-center rounded-full border border-gray-200 px-2 py-0.5 text-xs text-gray-600">
                      #{detail.themeName}
                      {typeof detail.themeRank === 'number' && !Number.isNaN(detail.themeRank) ? (
                        <span className="ml-1 font-semibold">{detail.themeRank}위</span>
                      ) : null}
                    </span>
                  ) : null}
                </div>
              </div>
            </section>

            {/* 점수 카드 */}
            <section className="px-4 pt-4 pb-2">
              <div className="summary-card">
                <div className="grid grid-cols-3 gap-4">
                  <div className="text-center">
                    <div className="label mb-1">재무점수</div>
                    <div className={`value text-3xl md:text-4xl font-extrabold tabular-nums ${colorByScore(detail.finance)}`}>
                      {detail.finance}
                    </div>
                  </div>
                  <div className="text-center">
                    <div className="label mb-1">뉴스온도</div>
                    <div className="value text-4xl md:text-5xl leading-none">
                      <NewsTone tone={detail.tone} />
                    </div>
                  </div>
                  <div className="text-center">
                    <div className="label mb-1">종합점수</div>
                    <div className={`value text-3xl md:text-4xl font-extrabold tabular-nums flex items-center justify-center gap-1 ${colorByScore(detail.score)}`}>
                      {detail.score} <span aria-hidden className="text-2xl">{getRecommendation(detail.score).emoji}</span>
                    </div>
                    <div className="mt-1 text-xs text-gray-500">{getRecommendation(detail.score).label}</div>
                  </div>
                </div>
              </div>
            </section>

            {/* 주식 설명(= 뉴스 근거) */}
            <section className="px-4 pt-3 pb-1">
              <h3 className="section-title">주식 설명</h3>
            </section>
            <section className="px-4 pb-4">
              <div className="summary-card-slim">
                {detail.basis && detail.basis.length > 0 ? (
                  <ul className="list-disc pl-5 space-y-1 text-sm text-gray-700 py-3">
                    {detail.basis.map((reason, i) => (
                      <li key={i}>{reason}</li>
                    ))}
                  </ul>
                ) : (
                  <div className="py-6 text-sm text-gray-500 text-center">설명(근거) 데이터가 없습니다.</div>
                )}
              </div>
            </section>

            {/* 관련 뉴스 링크 */}
            <section className="px-4 pt-3 pb-1">
              <h3 className="section-title">관련 뉴스</h3>
            </section>
            <section className="px-4 pb-4">
              <div className="summary-card-slim">
                {detail.news && detail.news.length > 0 ? (
                  <ul className="mt-2 divide-y divide-gray-100">
                    {detail.news.map((n, i) => (
                      <li key={i} className="py-2 flex items-center justify-between">
                        <div className="min-w-0 pr-2">
                          <div className="text-[15px] md:text-[16px] text-gray-800 truncate">{n.title || n.url}</div>
                        </div>
                        {n.url && (
                          <a
                            href={n.url}
                            target="_blank"
                            rel="noreferrer"
                            className="ml-2 text-gray-500 hover:text-blue-600 text-lg"
                            aria-label="뉴스 바로가기"
                          >
                            📰
                          </a>
                        )}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div className="py-6 text-sm text-gray-500 text-center">연동된 뉴스가 없습니다.</div>
                )}
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  )
}
