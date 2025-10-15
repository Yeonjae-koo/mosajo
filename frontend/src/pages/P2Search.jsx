import React, { useEffect, useMemo, useRef, useState } from 'react'
import './P2Search.css'
import logo from '../assets/logo.png'
import { api } from '../api/mosajo'

// 특수문자 이스케이프
const escapeReg = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

// 매칭 하이라이트 (이름/코드 둘 다)
function highlight(text, q) {
  if (!q) return text
  const parts = String(text).split(new RegExp(`(${escapeReg(q)})`, 'gi'))
  return parts.map((p, i) =>
    p.toLowerCase() === q.toLowerCase()
      ? <mark key={i} className="bg-yellow-100">{p}</mark>
      : <span key={i}>{p}</span>
  )
}

const RECENT_KEY = 'p2_recent_queries_v1'

export default function P2Search({ onCancel, onSelect }) {
  const [q, setQ] = useState('')
  const [idx, setIdx] = useState(-1)
  const [isComposing, setIsComposing] = useState(false) // 한글 IME 조합 중 여부
  const [recents, setRecents] = useState([])

  // 결과/상태 (백엔드)
  const [results, setResults] = useState([]) // [{stock_id, name, code}]
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const listRef = useRef(null)

  // 최근 검색어 로드
  useEffect(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(RECENT_KEY) || '[]')
      if (Array.isArray(saved)) setRecents(saved)
    } catch {}
  }, [])

  // 최근 검색어 저장/삭제 유틸
  const saveRecent = (label) => {
    const trimmed = String(label).trim()
    if (!trimmed) return
    const next = [trimmed, ...recents.filter(r => r !== trimmed)].slice(0, 10)
    setRecents(next)
    localStorage.setItem(RECENT_KEY, JSON.stringify(next))
  }
  const removeRecent = (label) => {
    const next = recents.filter(r => r !== label)
    setRecents(next)
    localStorage.setItem(RECENT_KEY, JSON.stringify(next))
  }
  const clearRecents = () => {
    setRecents([])
    localStorage.setItem(RECENT_KEY, JSON.stringify([]))
  }

  // 🔎 디바운스 검색 (엔드포인트: GET /api/search?q=&limit=&offset=)
  useEffect(() => {
    let cancelled = false
    setError('')

    const trimmed = q.trim()
    if (!trimmed) {
      setResults([])
      setIdx(-1)
      setLoading(false)
      return
    }

    setLoading(true)
    const t = setTimeout(async () => {
      try {
        const res = await api.search(trimmed, 10, 0)
        const raw = res?.items ?? []
        // 백엔드 키(stock_id, stock_name, stock_code)에 맞춘 정규화
        const normalized = raw.map((it) => ({
          stock_id: it.stock_id,
          name: it.stock_name ?? '',
          code: it.stock_code != null ? String(it.stock_code).padStart(6, '0') : '',
        }))
        if (!cancelled) {
          setResults(normalized)
          setIdx(normalized.length ? 0 : -1)
        }
      } catch (e) {
        console.error('search failed', e)
        if (!cancelled) {
          setError('검색 중 오류가 발생했습니다.')
          setResults([])
          setIdx(-1)
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }, 200)

    return () => { clearTimeout(t); cancelled = true }
  }, [q])

  const doSelect = (it) => {
    // 최근 검색어에 "이름 (코드)" 형태 저장
    saveRecent(`${it.name} (${it.code})`)
    // 부모에 stock_id 전달 (상세 페이지 이동에 사용)
    onSelect?.(it.stock_id)
  }

  const onKeyDown = (e) => {
    if (isComposing) return
    if (e.key === 'Escape') { onCancel?.(); return }
    if (!results.length) return

    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setIdx(prev => (prev + 1) % results.length)
    }
    if (e.key === 'ArrowUp') {
      e.preventDefault()
      setIdx(prev => (prev - 1 + results.length) % results.length)
    }
    if (e.key === 'Enter') {
      e.preventDefault()
      if (idx >= 0) doSelect(results[idx])
      else if (results.length === 1) doSelect(results[0])
    }
  }

  // 최근 검색어 클릭 시: q를 이름으로 채워서 결과 표시
  const useRecent = (label) => {
    // "이름 (코드)" → 이름만 추출
    const m = label.match(/^(.*?)(?:\s*\(([^)]+)\))?$/)
    const nextQ = m ? m[1].trim() : label
    setQ(nextQ)
  }

  return (
    <div className="app-mobile-frame h-[100dvh] bg-white flex flex-col">
      {/* 헤더(고정): 뒤로 + 로고 */}
      <header className="h-14 flex items-center px-4 border-b border-gray-200 bg-white/95">
        <div className="flex items-center gap-2">
          <button
            onClick={onCancel}
            className="p-2 -ml-2 rounded-xl hover:bg-gray-100 active:scale-[0.98] transition"
            aria-label="뒤로"
          >
            <span className="text-lg leading-none">{'<'}</span>
          </button>
          <img src={logo} alt="Mosajo" className="w-6 h-6" />
          <span className="text-base font-semibold">Mosajo</span>
        </div>
      </header>

      {/* 검색바 + 결과/최근 */}
      <main className="flex-1 bg-white overflow-y-auto no-scrollbar">
        {/* 검색바: sticky */}
        <div className="sticky top-0 z-10 bg-white/90 backdrop-blur border-b border-gray-200">
          <div className="flex items-center bg-gray-100 rounded-2xl px-3 mx-3 my-2">
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-gray-500" viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <circle cx="11" cy="11" r="7" strokeWidth="2"/><line x1="21" y1="21" x2="16.65" y2="16.65" strokeWidth="2"/>
            </svg>
            <input
              autoFocus
              value={q}
              onChange={e => setQ(e.target.value)}
              onKeyDown={onKeyDown}
              onCompositionStart={() => setIsComposing(true)}
              onCompositionEnd={() => setIsComposing(false)}
              placeholder="종목명/코드 검색"
              className="h-10 flex-1 bg-transparent outline-none text-sm px-2"
              role="combobox"
              aria-expanded={!!q}
              aria-controls="search-results"
              aria-activedescendant={idx >= 0 ? `opt-${idx}` : undefined}
            />
            {q && (
              <button onClick={() => setQ('')} className="text-xs text-gray-500 px-1 py-0.5 hover:underline">초기화</button>
            )}
          </div>
        </div>

        {/* 결과 리스트 */}
        {q && (
          <ul
            id="search-results"
            ref={listRef}
            className="divide-y divide-gray-100"
            role="listbox"
          >
            {loading && (
              <li className="px-4 py-8 text-center text-sm text-gray-500">검색 중…</li>
            )}
            {!loading && error && (
              <li className="px-4 py-8 text-center text-sm text-red-600">{error}</li>
            )}
            {!loading && !error && results.map((it, i) => (
              <li key={`${it.stock_id}-${it.code}`} id={`opt-${i}`} role="option" aria-selected={idx === i}>
                <button
                  onClick={() => doSelect(it)}
                  onMouseEnter={() => setIdx(i)}
                  className={`w-full text-left px-4 py-3 hover:bg-gray-50 ${idx===i ? 'active-row' : ''}`}
                >
                  <div className="text-sm font-medium">{highlight(it.name, q)}</div>
                  <div className="text-xs text-gray-500">{highlight(it.code, q)}</div>
                </button>
              </li>
            ))}
            {!loading && !error && results.length === 0 && (
              <li className="px-4 py-8 text-center text-sm text-gray-500">검색 결과가 없습니다</li>
            )}
          </ul>
        )}

        {/* 최근 검색어 (q 없을 때) */}
        {!q && (
          <section className="px-4 py-4">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-semibold text-gray-600">최근 검색어</h3>
              {recents.length > 0 && (
                <button onClick={clearRecents} className="text-xs text-gray-500 hover:underline">전체 삭제</button>
              )}
            </div>
            {recents.length === 0 ? (
              <div className="text-sm text-gray-400">최근 검색어가 없습니다.</div>
            ) : (
              <ul className="divide-y divide-gray-100">
                {recents.map((r, i) => (
                  <li key={`${r}-${i}`}>
                    <div className="flex items-center justify-between">
                      <button
                        onClick={() => useRecent(r)}
                        className="flex-1 text-left px-0 py-3 hover:underline text-sm"
                      >
                        {r}
                      </button>
                      <button
                        onClick={() => removeRecent(r)}
                        className="px-2 py-3 text-gray-400 hover:text-gray-600"
                        aria-label="검색어 삭제"
                        title="삭제"
                      >
                        ×
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}
      </main>
    </div>
  )
}
