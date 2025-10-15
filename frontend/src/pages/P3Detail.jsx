import React, { useEffect, useState, useMemo } from 'react'
import './P3Detail.css'
import logo from '../assets/logo.png'
import PerDistributionChart from "../components/PerDistributionChart";
import { api } from '../api/mosajo'

// 조건부 설명 문구
function getMeanVsCurrent(mean, current) {
  return mean > current
    ? "🔵 이익 대비 주가가 저렴해요. 시장에서 덜 주목받고 있어요."
    : "🔴 이익 대비 주가가 높아요. 다소 고평가된 상태일 수 있어요.";
}
function getCurrentVsExpected(current, expected) {
  return expected > current
    ? "🔴 앞으로 이익이 늘어 성장할 수 있어요."
    : "🔵 향후 이익이 줄어들 가능성이 있어요.";
}
function getMessage(score) {
  if ((score ?? 0) < 50) {
    return "이 기업의 예측 PER은 업계 평균보다 낮아서 저평가된 편입니다."
  }
  return "이 기업의 예측 PER은 업계 평균보다 높아서 고평가된 편입니다."
}

export default function P3Detail({ stockId, onBack }) {
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [detail, setDetail] = useState(null)       // { name, code, score, sectionName, themes[] }
  const [sectionRank, setSectionRank] = useState(null) // { rank_in_section, total_in_section }
  const [perStats, setPerStats] = useState(null)   // { mean, std, current, expected }

  useEffect(() => {
    let cancelled = false
    const id = Number(stockId)
    if (!Number.isFinite(id)) {
      setError('유효한 종목 ID가 아닙니다.')
      setLoading(false)
      return
    }

    setLoading(true)
    setError('')

    ;(async () => {
      try {
        // 1) 상세
        const d = await api.stockDetail(id)
        const st = d?.stock || {}
        const themes = Array.isArray(d?.themes) ? d.themes : []

        const normDetail = {
          name: st.stock_name || '',
          code: st.stock_code != null ? String(st.stock_code).padStart(6, '0') : '',
          score: st.stock_score ?? null, // 없을 수 있음
          sectionName: st.section_name || '', // LEFT JOIN으로 들어온 섹션명
          themes: themes.map(t => ({
            code: t.theme_code,
            name: t.theme_name || t.theme_code
          })),
        }

        // 2) 섹션 랭킹
        const r = await api.stockRankInSection(id)
        const normRank = r ? {
          rank_in_section: r.rank_in_section ?? null,
          total_in_section: r.total_in_section ?? null,
          section_name: r.section_name || normDetail.sectionName || '',
        } : null

        // 3) PER 통계
        const p = await api.stockPerStats(id)
        const normPer = p ? {
          mean: p.industry_mean_per ?? null,
          std: p.industry_std_per ?? null,
          current: p.current_per ?? null,
          expected: p.expected_per ?? null,
          section_name: p.section_name || normRank?.section_name || normDetail.sectionName || '',
        } : null

        if (!cancelled) {
          setDetail(normDetail)
          setSectionRank(normRank)
          setPerStats(normPer)
        }
      } catch (e) {
        console.error('[P3Detail] load failed', e)
        if (!cancelled) setError('데이터를 불러오지 못했습니다.')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()

    return () => { cancelled = true }
  }, [stockId])

  const score = detail?.score
  const emoji = (score ?? 0) >= 50 ? '👍' : '👎'
  const message = getMessage(score ?? 0)

  const chipLabel = useMemo(() => {
    // 섹션(업계) 랭킹 정보
    const secName = sectionRank?.section_name || detail?.sectionName || ''
    const rankTxt = (sectionRank?.rank_in_section != null && sectionRank?.total_in_section != null)
      ? `${sectionRank.rank_in_section}위`
      : null
    return { secName, rankTxt }
  }, [sectionRank, detail])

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
        {loading && <div className="py-16 text-center text-gray-500">불러오는 중…</div>}
        {!loading && error && <div className="py-16 text-center text-red-600">{error}</div>}

        {!loading && !error && detail && (
          <>
            {/* 종목 타이틀 */}
            <section className="px-4 pt-3 pb-2 bg-white border-b border-gray-100">
              <div className="flex flex-wrap items-start gap-2">
                {/* 종목명: 줄바꿈 허용 */}
                <div className="flex-1 min-w-[40%] whitespace-normal break-words">
                  <div className="text-xl font-semibold leading-snug">
                    {detail.name}
                  </div>
                  <div className="text-sm text-gray-500 leading-tight">
                    {detail.code}
                  </div>
                </div>

                {/* 업계순위: 한 줄 유지, 좁아지면 아래 줄로 떨어지고 그 줄의 오른쪽에 정렬 */}
                {chipLabel.secName && (
                  <div className="shrink-0 whitespace-nowrap text-xs text-gray-600 ml-auto text-right">
                    <span className="inline-flex items-center rounded-full border border-gray-200 px-2 py-0.5">
                      #{chipLabel.secName}
                      {chipLabel.rankTxt && <span className="ml-1 font-semibold">{chipLabel.rankTxt}</span>}
                    </span>
                  </div>
                )}
              </div>
            </section>





            {/* “...의 위치는?” 섹션 */}
            <section className="px-4 pt-4 pb-3 bg-white border-b border-gray-100">
              <div className="flex items-center justify-between">
                <div className="text-lg font-semibold">
                  <span className="text-red-500 mr-1">?</span> {detail.name}의 위치는?
                </div>
                <div className="flex items-center gap-2 text-2xl font-bold">
                  {score != null ? score : '-'}
                  <span>{score != null ? emoji : '🤔'}</span>
                </div>
              </div>
              <p className="mt-2 text-xs text-gray-600">{message}</p>
            </section>

            {/* PER 분포 차트 */}
            <section className="px-4 pt-3 pb-2">
              {perStats ? (
                <PerDistributionChart
                  mean={perStats.mean}
                  std={perStats.std}
                  current={perStats.current}
                  expected={perStats.expected}
                />
              ) : (
                <div className="text-center text-gray-500 text-sm py-8">PER 데이터를 불러오는 중이거나 없습니다.</div>
              )}
            </section>

            {/* 설명 카드 */}
            <section className="px-4 pr-2 pt-2 pb-2">
              <div className="rounded-2xl border border-gray-200 bg-white shadow-sm">
                <ul className="divide-y divide-gray-100">
                  {/* 평균 vs 현재 */}
                  <li className="p-4 px-3">
                    <div className="flex items-start gap-2">
                      <span className="text-red-500">❗</span>
                      <h4 className="font-semibold text-[15px] leading-tight">평균 PER vs 현재 PER</h4>
                    </div>
                    <div className="mt-1 pl-1 flex items-start gap-2 text-xs text-gray-700">
                      <p>{getMeanVsCurrent(perStats?.mean ?? 0, perStats?.current ?? 0)}</p>
                    </div>
                  </li>
                  {/* 현재 vs 예측 */}
                  <li className="p-4 px-3">
                    <div className="flex items-start gap-2">
                      <span className="text-red-500">❗</span>
                      <h4 className="font-semibold text-[15px] leading-tight">현재 PER vs 예측 PER</h4>
                    </div>
                    <div className="mt-1 pl-1 flex items-start gap-2 text-xs text-gray-700">
                      <p>{getCurrentVsExpected(perStats?.current ?? 0, perStats?.expected ?? 0)}</p>
                    </div>
                  </li>
                </ul>
              </div>
            </section>

            {/* PER 설명 토글 */}
            <section className="px-4 pt-3 pb-6">
              <div className="rounded-2xl border border-gray-200 bg-white shadow-sm divide-y divide-gray-100">
                <details className="group">
                  <summary className="flex items-center justify-between cursor-pointer py-3 px-2 select-none">
                    <div className="flex items-center gap-2">
                      <span className="text-[13px] font-bold text-green-700">💚 PER(주가수익비율)이란?</span>
                    </div>
                    <span className="text-green-600 transition-transform group-open:rotate-180">▾</span>
                  </summary>
                  <div className="px-6 pb-3 text-[12px] leading-snug text-gray-600/90">
                    PER은 "Price-to-Earnings Ratio"의 줄임말로,<br />
                    현재 주가가 그 회사가 벌어들이는 이익에 비해 얼마나 높은지를 알려주는 지표입니다.
                  </div>
                </details>

                <details className="group">
                  <summary className="flex items-center justify-between cursor-pointer py-3 px-2 select-none">
                    <div className="flex items-center gap-2">
                      <span className="text-[13px] font-bold text-green-700">💚 PER 예측이란?</span>
                    </div>
                    <span className="text-green-600 transition-transform group-open:rotate-180">▾</span>
                  </summary>
                  <div className="px-6 pb-3 text-[12px] leading-snug text-gray-600/90">
                    재무지표의 주요 칼럼&뉴스 온도를 종합해 앞으로의 PER을 예측합니다.
                  </div>
                </details>
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  )
}
