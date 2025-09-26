import React, { useEffect, useMemo, useState } from 'react'
import './P1List.css'
import logo from '../assets/logo.png'
import { api } from '../api/mosajo'

// ✅ 탭: 종합 + 5개 테마
const TABS = ['종합', '반도체', 'AI', '로봇', '바이오', '전기차']

// ✅ 테마별 종목 목록
const THEME_DATA = {
  '반도체': [
    { name: '삼성전자', code: '005930', score: 88 },
    { name: 'SK하이닉스', code: '000660', score: 86 },
    { name: '한미반도체', code: '042700', score: 73 },
    { name: '이수페타시스', code: '007660', score: 67 },
    { name: 'DB하이텍', code: '000990', score: 62 },
  ],
  'AI': [
    { name: '이스트소프트', code: '047560', score: 70 },
    { name: '솔트룩스', code: '304100', score: 66 },
    { name: '마음AI', code: '367340', score: 58 },
    { name: '코난테크놀로지', code: '402030', score: 54 },
    { name: '폴라리스AI', code: '183190', score: 50 },
  ],
  '로봇': [
    { name: '두산로보틱스', code: '454910', score: 72 },
    { name: '레인보우로보틱스', code: '277810', score: 69 },
    { name: '유진로봇', code: '056080', score: 57 },
    { name: '티로보틱스', code: '117730', score: 52 },
    { name: '휴림로봇', code: '090710', score: 41 },
  ],
  '바이오': [
    { name: '셀트리온', code: '068270', score: 29 },
    { name: '삼성바이오로직스', code: '207940', score: 65 },
    { name: '유한양행', code: '000100', score: 59 },
    { name: 'SK바이오팜', code: '326030', score: 55 },
    { name: '알테오젠', code: '196170', score: 53 },
  ],
  '전기차': [
    { name: 'LG에너지솔루션', code: '373220', score: 84 },
    { name: '삼성SDI', code: '006400', score: 76 },
    { name: '에코프로비엠', code: '247540', score: 63 },
    { name: '포스코퓨처엠', code: '003670', score: 60 },
    { name: 'SK이노베이션', code: '096770', score: 57 },
  ],
}


// ✅ 백엔드 theme_code 매핑(한글 → code)
const NAME_TO_CODE = {
  '반도체': 'SEMI',
  'AI': 'AI',
  '로봇': 'ROBOT',
  '바이오': 'BIO',
  '전기차': 'ENERGY',
}
/** ✅ 종합 = 모든 테마 합쳐 점수 내림차순 → TOP 10
 *  원래 테마명(theme) 보존 + rank 부여
 */
const ALL = Object.entries(THEME_DATA)
  .flatMap(([theme, arr]) => arr.map(it => ({ ...it, theme })))
  .sort((a, b) => b.score - a.score)
  .slice(0, 10)
  .map((it, i) => ({ ...it, rank: i + 1 }))

function withRankAndTheme(list, theme) {
  return list
    .slice()
    .sort((a, b) => b.score - a.score)
    .map((it, i) => ({ ...it, theme, rank: i + 1 }))
}

function getList(theme) {
  if (theme === '종합') return ALL
  return withRankAndTheme(THEME_DATA[theme] || [], theme)
}

function emojiByScore(score) {
  if (score >= 70) return '👍'
  if (score >= 30) return '👌'
  return '👎'
}
function colorByScore(score) {
  if (score >= 70) return 'text-green-600'
  if (score >= 30) return 'text-yellow-600'
  return 'text-red-600'
}

export default function P1List({
  activeTheme = '종합',
  onChangeTheme = () => {},
  onOpenSearch,         // 우상단 검색 아이콘 → P2로 이동
  onSelectStock,
}) {
  const [active, setActive] = useState(activeTheme)
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => { onChangeTheme(active) }, [active])

  const title = useMemo(() => (active === '종합' ? '종합 랭킹' : `${active} 랭킹`), [active])

  useEffect(() => {
    setLoading(true)
// 1) 기존 동작 그대로: 하드코딩 폴백 먼저 반영(즉시 렌더)
    const t = setTimeout(() => {
      setItems(getList(active).map(it => ({ ...it, emoji: emojiByScore(it.score) })))
      setLoading(false)
    }, 150)

// 2) 백엔드 결과가 오면 대체 (실패/빈 배열이면 폴백 유지)
let cancelled = false
;(async () => {
  try{
    const code = active === '종합' ? 'ALL' : (NAME_TO_CODE[active] ?? active)
    const res = await api.rankings(code, 10)// /api/themes/{code}/rankings?limit=10
    const raw = res?.items ?? []
    if (!raw.length || cancelled) return
    
    const normalized = raw.map((it, i) => {
      const name = it.stock_name ?? it.name ?? ''
      const code = String(it.stock_code ?? it.code ?? '').padStart(6, '0')
      const score = Number(it.score_total ?? it.score ?? it.score_finance ?? 0)
      return {
        name, code, score,
        theme: active,     // 화면 표시용: 현재 탭명
        rank: i + 1,
        emoji: emojiByScore(score),
      }
    })
    if (!cancelled) setItems(normalized)
  } catch (e){
}
}) ()
    return () => {
      clearTimeout(t)
      cancelled = true
    }
  }, [active])

  return (
    <div className="app-mobile-frame h-[100dvh] bg-white flex flex-col">
      {/* (고정) 상단 헤더: 로고 + Mosajo, 우측 검색 아이콘 */}
      <header className="h-14 flex items-center justify-between px-4 border-b border-gray-200 bg-white/95">
        <div className="flex items-center gap-2">
          {/* ⬅️ P2의 뒤로 버튼과 동일 클래스의 '투명 버튼'로 교체 */}
          <button
            className="p-2 -ml-2 opacity-0 pointer-events-none select-none"
            aria-hidden
            tabIndex={-1}
          >
            <span className="text-lg leading-none">{'<'}</span>
          </button>

          <img src={logo} alt="Mosajo" className="w-6 h-6" />
          <span className="text-base font-semibold">Mosajo</span>
        </div>
        <button
          onClick={onOpenSearch}
          className="p-2 rounded-xl hover:bg-gray-100 active:scale-[0.98] transition"
          aria-label="검색 열기"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <circle cx="11" cy="11" r="7" strokeWidth="2" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" strokeWidth="2" />
          </svg>
        </button>
      </header>

      {/* (스크롤 컨테이너) — 여기만 스크롤 */}
      <main className="flex-1 overflow-y-auto no-scrollbar bg-gray-50">
        {/* (고정) 제목 + 탭 바: main 내부 sticky */}
        <div className="sticky top-0 z-10 bg-white/90 backdrop-blur border-b border-gray-200">
          {/* 제목 영역: 종합 랭킹(또는 테마 랭킹) */}
          <div className="px-4 pt-3 pb-2">
            <h2 className="text-sm font-semibold">{title}</h2>
          </div>
          {/* 탭 바 */}
          <div className="flex overflow-x-auto no-scrollbar px-2 py-2 gap-2">
            {TABS.map(tab => (
              <button
                key={tab}
                onClick={() => setActive(tab)}
                className={`tab-btn ${active === tab ? 'is-active' : ''}`}
                aria-pressed={active === tab}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>

        {/* (스크롤되는) 리스트 */}
        {loading && <div className="py-16 text-center text-gray-500">불러오는 중…</div>}
        {!loading && (
          <ul className="divide-y divide-gray-200">
            {items.map(item => (
              <li key={item.code}>
                <button
                  onClick={() => onSelectStock && onSelectStock(item)}
                  className="w-full flex items-center justify-between px-4 py-3 hover:bg-white active:bg-gray-50 text-left"
                >
                  <div className="flex items-center gap-3">
                    <span className="rank-badge" aria-label={`순위 ${item.rank}`}>{item.rank}</span>
                    <div>
                      <div className="text-sm font-semibold leading-tight">{item.name}</div>
                      <div className="text-xs text-gray-500 leading-tight">
                        {item.code} · {item.theme /* 종합에서 원래 테마 표시 */}
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="flex items-center justify-end gap-1.5 leading-none">
                      <span className={`text-xl font-extrabold tabular-nums ${colorByScore(item.score)}`}>
                        {item.score}
                      </span>
                      <span className="text-lg" aria-hidden>{item.emoji}</span>
                    </div>
                  </div>
                </button>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  )
}
