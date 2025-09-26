import React, { useEffect, useMemo, useState} from 'react'
import './P3Detail.css'
import logo from '../assets/logo.png'
import { api } from '../api/mosajo'

function getRecommendation(score) {
  if (score >= 70) return { label: '비중 확대 추천', emoji: '👍' }
  if (score >= 30) return { label: '중립 유지', emoji: '👌' }
  return { label: '비중 축소', emoji: '👎' }
}

// 점수 색상 결정 함수
function colorByScore(score) {
  if (score >= 70) return 'text-green-600'
  if (score >= 30) return 'text-yellow-600'
  return 'text-red-600'
}
function NewsTone({ tone }) {
  const map = { positive: '🙂', neutral: '😐', negative: '🙁' }
  return <span aria-label={`뉴스온도: ${tone}`}>{map[tone] || '😐'}</span>
}

const DEMO_NEWS = [
  { title: "Samsung has fighting shot to close AI marathon gap", url: 'https://www.reuters.com/commentary/breakingviews/samsung-has-fighting-shot-close-ai-marathon-gap-2025-09-23/?utm_source=chatgpt.com', snippet: 'Samsung has fighting shot to close AI marathon gap' },
  { title: "It's going to be raining dollars over at Samsung: A stamp of approval by Nvidia, plus an incoming price hike for DRAM chips, has lifted shares out of the doldrums", url: 'https://www.pcgamer.com/hardware/memory/its-going-to-be-raining-dollars-over-at-samsung-a-stamp-of-approval-by-nvidia-plus-an-incoming-price-hike-for-dram-chips-has-lifted-shares-out-of-the-doldrums/?utm_source=chatgpt.com', snippet: 'Samsung’s HBM3E gets Nvidia approval + DRAM 가격 인상 전망' },
]

export default function P3Detail({ stock, onBack }) {
  //기존 폴백대상(초기값)
  const fallback = {name: '삼성전자', code: '005930', score: 77, finance: 89, tone: 'neutral', theme: '반도체', themeRank: 1 }
  const [target, setTarget] = useState(stock || fallback)
  const [loading, setLoading] = useState(false)
  
  //백엔드에서 상세 가져오기: stock_id 있으면 바로, 없으면 검색→상세
  useEffect(() => {
    let cancelled =false
    const ctrl = new AbortController()

    async function resolveAndFetchDetail(){
      try {
        setLoading(true)

        // 1) stock_id가 이미 있으면 우선 사용
        let stockId = stock?.stock_id ?? stock?.id
        // 2) 없으면 code -> search로 id 조회 (code 없으면 name으로)
        if(!stockId) {
          const q = stock?.code || stock?.name
          if(q) {
            const res = await api.search(q, 1, 0, { signal: ctrl.signal})
            const first = res?.items?.[0]
            stockId = first?.stock_id
          }
        }
        if (!stockId) return

         // 3) 상세 조회
        const detail = await api.stockDetail(stockId, { signal: ctrl.signal })
        if (cancelled) return

        const base = detail?.stock ?? {}
        const latest = detail?.latest_score ?? {}
        const themes = detail?.themes ?? []

        // 4) 화면에서 쓰는 형태로 정규화
        const normalized = {
          name: base.stock_name || stock?.name || fallback.name,
          code: String(base.stock_code || stock?.code || fallback.code).padStart(6, '0'),
          score: Number(latest.score_total ?? stock?.score ?? fallback.score),
          finance: Number(latest.score_finance ?? stock?.finance ?? 80),
          tone: 'neutral', // 백엔드에 tone 없음 → 폴백
          theme: themes?.[0]?.theme_name || stock?.theme || '테마',
          themeRank: stock?.themeRank ?? 1,
          news: DEMO_NEWS, // 백엔드 연동 전까지 데모 유지
        }

        setTarget(normalized)
      } catch(_e) {
        //폴백 유지
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    resolveAndFetchDetail()
    return () => { cancelled = true; ctrl.abort() }
  }, [stock])

  const rec = useMemo(() => getRecommendation(target.score), [target.score])

  return (
    <div className="app-mobile-frame h-[100dvh] bg-white flex flex-col">
      {/* 헤더: < 로고 Mosajo (P2와 동일 정렬) */}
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
        {/* 종목 타이틀 블록 (헤더 아래) */}
        <section className="px-4 pt-3 pb-2 bg-white border-b border-gray-100">
          <div className="flex items-start justify-between">
            <div>
              <div className="text-xl font-semibold leading-tight">{target.name}</div>
              <div className="text-sm text-gray-500 leading-tight">{target.code}</div>
            </div>
            <div className="shrink-0">
              <span className="inline-flex items-center rounded-full border border-gray-200 px-2 py-0.5 text-xs text-gray-600">
                #{target.theme || '테마'} <span className="ml-1 font-semibold">{target.themeRank ?? 1}위</span>
              </span>
            </div>
          </div>
        </section>

        {/* 점수 카드 */}
        <section className="px-4 pt-4 pb-2">
          <div className="summary-card">
            <div className="grid grid-cols-3 gap-4">
              <div className="text-center">
                <div className="label mb-1">재무점수</div>
                <div className={`value text-3xl md:text-4xl font-extrabold tabular-nums ${colorByScore(target.finance ?? 80)}`}>
                  {target.finance ?? 80}
                </div>
              </div>
              <div className="text-center">
                <div className="label mb-1">뉴스온도</div>
                <div className="value text-4xl md:text-5xl leading-none">
                  <NewsTone tone={target.tone || 'neutral'} />
                </div>
              </div>
              <div className="text-center">
                <div className="label mb-1">종합점수</div>
                <div className={`value text-3xl md:text-4xl font-extrabold tabular-nums flex items-center justify-center gap-1 ${colorByScore(target.score)}`}>
                  {target.score} <span aria-hidden className="text-2xl">{rec.emoji}</span>
                </div>
              </div>
            </div>
          </div>
        </section>


        {/* 주식 설명 (카드) */}
        <section className="px-4 pt-3 pb-1">
          <h3 className="section-title">주식 설명</h3>
        </section>
        <section className="px-4 pb-4">
          <div className="summary-card-slim">
            <div className="mt-3">
              <div className="text-sm font-semibold mb-1">단기 부담 요인</div>
              <ul className="list-disc pl-5 space-y-1 text-sm text-gray-700">
                <li>HBM3E(고대역폭 메모리) 경쟁 심화로 메모리 시장 점유율 압박 가능성.</li>
                <li>DRAM/NAND 메모리 가격 인상 영향으로 일부 부문 원가 부담.</li>
                <li>리스크 관리, 미국 수출 규제 등 대외 변수 모니터링 필요.</li>
              </ul>
            </div>

            <div className="mt-4">
              <div className="text-sm font-semibold mb-1">긍정 요인 / 중장기 기대</div>
              <ul className="list-disc pl-5 space-y-1 text-sm text-gray-700">
                <li>NVIDIA 인증 통한 HBM3E 수요 증가 기대.</li>
                <li>AI 서버 투자 확대에 따른 메모리 수요 구조적 성장.</li>
                <li>XR 프로젝트(예: Moohan) 등 신규 기기/플랫폼 모멘텀.</li>
              </ul>
            </div>
          </div>
        </section>
        

        {/* 관련 뉴스 링크 (카드) */}
      <section className="px-4 pt-3 pb-1">
        <h3 className="section-title">관련 뉴스</h3>
      </section>
      <section className="px-4 pb-4">
        <div className="summary-card-slim">
          <ul className="mt-2 divide-y divide-gray-100">
            {(target.news || DEMO_NEWS).map((n, i) => (
              <li key={i} className="py-2 flex items-center justify-between">
                {/* 제목은 고정 텍스트 (회색) */}
                <span className="text-[15px] md:text-[16px] text-gray-800">
                  {n.title}
                </span>
                {/* 아이콘 링크만 컬러 강조 */}
                <a
                  href={n.url}
                  target="_blank"
                  rel="noreferrer"
                  className="ml-2 text-gray-500 hover:text-blue-600 text-lg"
                  aria-label="뉴스 바로가기"
                >
                  📰
                </a>
              </li>
            ))}
          </ul>
        </div>
      </section>


      </main>
    </div>
  )
}
