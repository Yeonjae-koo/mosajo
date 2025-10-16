import React, { useState, useEffect } from 'react'
import Splash from './pages/Splash.jsx'
import P1List from './pages/P1List.jsx'
import P2Search from './pages/P2Search.jsx'
import P3Detail from './pages/P3Detail.jsx'
import { getDbHealth } from './lib/api'

export default function App() {
  const [route, setRoute] = useState('splash')
  const [stockId, setStockId] = useState(null) // ✅ 항상 숫자 ID만 저장

  useEffect(() => {
    getDbHealth()
      .then(d => console.log('[health]', d))
      .catch(e => console.error('[health error]', e))
  }, [])

  
  const goto = (r) => () => setRoute(r)




  // ✅ 공통: 어떤 값이 오든 숫자 ID로 강제 변환
  const setAndGoDetail = (idOrObj) => {
    let id = idOrObj

    // 객체로 오면 가능한 키에서 추출
    if (id && typeof id === 'object') {
      id = id.stock_id ?? id.id ?? id.code ?? id // code가 오면 숫자로 못 바꿈 → 상세에서 실패 가능
    }
    // 문자열/숫자 모두 Number로 고정
    const numId = Number(id)

    // 디버그 로그
    console.log('[App] go detail with id:', id, '→', numId, 'type:', typeof id)

    if (!numId || Number.isNaN(numId)) {
      // 안전장치: 잘못된 값이면 라우팅 막기
      alert('유효한 종목 ID가 아닙니다.')
      return
    }
    setStockId(numId)
    setRoute('p3')
  }

  if (route === 'splash') return <Splash onFinish={() => setRoute('p1')} />

  if (route === 'p2') {
    return (
      <P2Search
        onCancel={goto('p1')}
        onSelect={(id) => setAndGoDetail(id)}
      />
    )
  }

  if (route === 'p3') {
    return (
      <P3Detail stockId={stockId} onBack={goto('p1')} />
    )
  }

  // route === 'p1'
  return (
    <P1List
      onOpenSearch={goto('p2')}
      onSelectStock={(id) => setAndGoDetail(id)}
    />
  )
}
