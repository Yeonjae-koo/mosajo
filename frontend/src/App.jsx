import React, { useState } from 'react'
import Splash from './pages/Splash.jsx'
import P1List from './pages/P1List.jsx'
import P2Search from './pages/P2Search.jsx'
import P3Detail from './pages/P3Detail.jsx'

export default function App() {
  const [route, setRoute] = useState('splash')
  const [selected, setSelected] = useState(null)

  const goto = (r) => () => setRoute(r)

  if (route === 'splash') return <Splash onFinish={() => setRoute('p1')} />

  if (route === 'p2') {
    return (
      <P2Search
        onCancel={goto('p1')}
        onSelect={(stk) => { setSelected(stk); setRoute('p3') }}
      />
    )
  }

  if (route === 'p3') {
    return <P3Detail stock={selected} onBack={goto('p1')} />
  }

  return (
    <P1List
      onOpenSearch={goto('p2')}
      onSelectStock={(stk) => { setSelected(stk); setRoute('p3') }}
    />
  )
}
