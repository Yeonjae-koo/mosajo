import React, { useEffect, useMemo, useState } from 'react'
import './P1List.css'
import logo from '../assets/logo.png'
import { api } from '../api/mosajo'

export default function P1List({
  onOpenSearch,               // 검색 페이지로 이동
  onSelectStock,              // 상세로 이동: onSelectStock(stockId)
}) {
  // 탭: API에서 받은 테마 + '종합'
  const [tabs, setTabs] = useState([{ code: 'ALL', name: '종합' }])
  const [active, setActive] = useState({ code: 'ALL', name: '종합' })

  // 리스트(항상 한 개)
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const title = useMemo(() => (active.code === 'ALL' ? '종합 랭킹' : `${active.name} 랭킹`), [active])

  // 1) 테마 목록 불러와 탭 구성 (중복 제거 없음)
  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const data = await api.themes() // { themes: [{theme_code, theme_name}, ...] }
        const serverTabs = (data?.themes ?? []).map(t => ({
          code: t.theme_code,
          name: t.theme_name || t.theme_code
        }))
        const nextTabs = [{ code: 'ALL', name: '종합' }, ...serverTabs]
        if (!cancelled) setTabs(nextTabs)
      } catch (e) {
        console.warn('themes load failed', e)
        // 실패해도 종합 탭만으로 동작 가능
      }
    })()
    return () => { cancelled = true }
  }, [])

  // 2) 탭 변경 시 해당 랭킹 10 불러와서 "하나의 리스트"에 표시
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError('')
    setItems([])

    ;(async () => {
      try {
        const res = await api.rankings(active.code, 10)  // /api/themes/{code}/rankings?limit=10
        const raw = res?.items ?? []

        // 기본 정규화
        let base = raw.map((it, idx) => {
          const score = Number(it.score_total ?? it.score ?? it.score_finance ?? 0)
          return {
            stock_id: it.stock_id ?? it.id,
            name: it.stock_name ?? it.name ?? '',
            code: String(it.stock_code ?? it.code ?? '').padStart(6, '0'),
            score,
            rank: idx + 1,
            emoji: score >= 70 ? '👍' : score >= 30 ? '👌' : '👎',
            themeName: active.code === 'ALL' ? '' : active.name, // 단일 테마 탭은 현재 탭명 사용
            themeCode: active.code === 'ALL' ? '' : active.code,
          }
        })

        // 종합(ALL): 각 종목 detail 호출해서 첫 번째 테마를 태그로 표시(태그는 무조건 1개)
        if (active.code === 'ALL' && base.length) {
          const cache = new Map()
          base = await Promise.all(base.map(async (it) => {
            try {
              if (!cache.has(it.stock_id)) {
                const d = await api.stockDetail(it.stock_id) // { themes: [{theme_code, theme_name}], ... }
                cache.set(it.stock_id, d)
              }
              const d = cache.get(it.stock_id)
              const firstTheme = (d?.themes ?? [])[0]
              return {
                ...it,
                themeName: firstTheme?.theme_name || '',
                themeCode: firstTheme?.theme_code || '',
              }
            } catch {
              return it
            }
          }))
        }

        if (!cancelled) setItems(base)
      } catch (e) {
        console.error('rankings load failed', e)
        if (!cancelled) setError('랭킹을 불러오지 못했습니다.')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()

    return () => { cancelled = true }
  }, [active])

  return (
    <div className="app-mobile-frame h-[100dvh] bg-white flex flex-col">
      {/* 헤더 */}
      <header className="h-14 flex items-center justify-between px-4 border-b border-gray-200 bg-white/95">
        <div className="flex items-center gap-2">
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

      {/* 본문 */}
      <main className="flex-1 overflow-y-auto no-scrollbar bg-gray-50">
        {/* 제목 + 탭(가로 스크롤) */}
        <div className="sticky top-0 z-10 bg-white/90 backdrop-blur border-b border-gray-200">
          <div className="px-4 pt-3 pb-2">
            <h2 className="text-sm font-semibold">{title}</h2>
          </div>
          <div className="flex overflow-x-auto no-scrollbar px-2 py-2 gap-2">
            {tabs.map(t => (
              <button
                key={t.code}
                onClick={() => setActive(t)}
                className={`tab-btn ${active.code === t.code ? 'is-active' : ''}`}
                aria-pressed={active.code === t.code}
                title={t.code}
              >
                {t.name}
              </button>
            ))}
          </div>
        </div>

        {/* 리스트(항상 단일 리스트) */}
        {loading && <div className="py-16 text-center text-gray-500">불러오는 중…</div>}
        {!loading && error && (
          <div className="py-8 px-4 text-center text-red-600">{error}</div>
        )}
        {!loading && !error && (
          <ul className="divide-y divide-gray-200">
            {items.map(item => (
              <li key={`${item.stock_id}-${item.code}`}>
                <button
                  onClick={() => onSelectStock && onSelectStock(item.stock_id)}
                  className="w-full flex items-center justify-between px-4 py-3 hover:bg-white active:bg-gray-50 text-left"
                >
                  <div className="flex items-center gap-3">
                    <span className="rank-badge" aria-label={`순위 ${item.rank}`}>{item.rank}</span>
                    <div>
                      <div className="text-sm font-semibold leading-tight">{item.name}</div>
                      <div className="text-xs text-gray-500 leading-tight flex items-center gap-1">
                        <span>{item.code}</span>
                        {item.themeName ? (
                          <span className="px-1.5 py-0.5 rounded-full border text-[10px] leading-none bg-white">
                            {item.themeName}
                          </span>
                        ) : null}
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="flex items-center justify-end gap-1.5 leading-none">
                      <span
                        className={`text-xl font-extrabold tabular-nums ${
                          item.score >= 70 ? 'text-green-600'
                          : item.score >= 30 ? 'text-yellow-600'
                          : 'text-red-600'
                        }`}
                      >
                        {item.score}
                      </span>
                      <span className="text-lg" aria-hidden>{item.emoji}</span>
                    </div>
                  </div>
                </button>
              </li>
            ))}
            {items.length === 0 && (
              <li className="py-12 text-center text-gray-500">데이터 없음</li>
            )}
          </ul>
        )}
      </main>
    </div>
  )
}
