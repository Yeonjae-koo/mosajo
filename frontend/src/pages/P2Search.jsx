import React, { useEffect, useMemo, useRef, useState } from 'react'
import './P2Search.css'
import logo from '../assets/logo.png'
import { api } from '../api/mosajo'

const DATA = [
  // 반도체
  { name: '삼성전자', code: '005930' },
  { name: 'SK하이닉스', code: '000660' },
  { name: '한미반도체', code: '042700' },
  { name: '이수페타시스', code: '007660' },
  { name: 'DB하이텍', code: '000990' },
  // AI
  { name: '이스트소프트', code: '047560' },
  { name: '솔트룩스', code: '304100' },
  { name: '마음AI', code: '367340' },
  { name: '코난테크놀로지', code: '402030' },
  { name: '폴라리스AI', code: '183190' },
  // 로봇
  { name: '두산로보틱스', code: '454910' },
  { name: '레인보우로보틱스', code: '277810' },
  { name: '유진로봇', code: '056080' },
  { name: '티로보틱스', code: '117730' },
  { name: '휴림로봇', code: '090710' },
  // 바이오
  { name: '셀트리온', code: '068270' },
  { name: '삼성바이오로직스', code: '207940' },
  { name: '유한양행', code: '000100' },
  { name: 'SK바이오팜', code: '326030' },
  { name: '알테오젠', code: '196170' },
  // 전기차
  { name: 'LG에너지솔루션', code: '373220' },
  { name: '삼성SDI', code: '006400' },
  { name: '에코프로비엠', code: '247540' },
  { name: '포스코퓨처엠', code: '003670' },
  { name: 'SK이노베이션', code: '096770' },
]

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

  //결과 로딩 상태 (백엔드)
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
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

  const localFiltered = useMemo(() => {
    if (!q) return []
    return DATA.filter(it => it.name.includes(q) || it.code.includes(q)).slice(0, 10)
  }, [q])
// 검색어가 바뀔 때: ① 즉시 폴백 표시 → ② 디바운스 후 서버 검색으로 대체
  useEffect(() => { //폴백 먼저 적용
    setResults(localFiltered)
    setIdx(results.length ? 0 : -1)
    if (!q) {
        setLoading(false)
        return
      }
    const ctrl = new AbortController()
    setLoading(true)
    const t = setTimeout(async () => {
      try {
        const res = await api.search(q, 10, 0, { signal: ctrl.signal })
        const raw = res?.items ?? []// 백엔드 → 표준 형태로 매핑
        const normalized = raw.map((it) => ({
          name: it.stock ?? it.name ?? '',
          code: String(it.stock_code ?? it.code ?? '').padStart(6, '0'),
        }))
        // 결과가 있으면 대체, 없으면 폴백 유지
        if (normalized.length) {
          setResults(normalized.slice(0, 10))
          setIdx(normalized.length ? 0 : -1)
        }
      } catch (e){
        // 네트워크 에러면 폴백 유지
      } finally {
        setLoading(false)
      }
    }, 200)
    return () => {
      clearTimeout(t)
      ctrl.abort()
    }
  }, [q, localFiltered])


  const doSelect = (it) => {
    // 최근 검색어에 name (code) 형태로 저장
    saveRecent(`${it.name} (${it.code})`)
    onSelect?.(it)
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
    // "이름 (코드)" 형태면 이름만 추출
    const m = label.match(/^(.*?)(?:\s*\(([^)]+)\))?$/)
    const nextQ = m ? m[1].trim() : label
    setQ(nextQ)
  }

  return (
    <div className="app-mobile-frame h-[100dvh] bg-white flex flex-col">
      {/* 헤더(고정):뒤로(<) 버튼 / | /  로고 + Mosajo */}
      <header className="h-14 flex items-center px-4 border-b border-gray-200 bg-white/95">
        <div className="flex items-center gap-2">
          {/* 뒤로(<) 버튼 */}
          <button
            onClick={onCancel}
            className="p-2 -ml-2 rounded-xl hover:bg-gray-100 active:scale-[0.98] transition"
            aria-label="뒤로"
          >
            <span className="text-lg leading-none">{'<'}</span>
          </button>

          {/* 로고 + Mosajo */}
          <img src={logo} alt="Mosajo" className="w-6 h-6" />
          <span className="text-base font-semibold">Mosajo</span>
        </div>
      </header>


      {/* 검색바(고정) + 결과/최근(스크롤) */}
      <main className="flex-1 bg-white overflow-y-auto no-scrollbar">
        {/* 검색바: main 내부 sticky */}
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
            {results.map((it, i) => (
              <li key={it.code} id={`opt-${i}`} role="option" aria-selected={idx === i}>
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
            {!results.length && (
              <li className="px-4 py-8 text-center text-sm text-gray-500">검색 결과가 없습니다</li>
            )}
          </ul>
        )}

        {/* 최근 검색어 리스트 (q 없을 때 노출) */}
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
