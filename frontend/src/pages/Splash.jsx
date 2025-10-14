import React, { useEffect, useState } from 'react'
import './Splash.css'
import logo from '../assets/logo.png'
import { api } from '../api/mosajo'

export default function Splash({ onFinish = () => {} }) {
  const [msg, setMsg] = useState('데이터 로딩 중')


  useEffect(() => {
    let done =false
    const ctrl = new AbortController ()

    const TIMEOUT_MS = 1500
    const run = async () => {
      try {
        setMsg('서버 연결 확인 중...')

        // 1) 헬스 체크 (타임아웃 적용)
        const health = api.health({ signal: ctrl.signal })
        const timeout = new Promise((_, rej) => setTimeout(() => rej(new Error('TIMEOUT')), TIMEOUT_MS))
        await Promise.race([health, timeout])

        setMsg('초기 데이터 준비 중')

        // 2) 프리페치(실패해도 무시)
        await api.prefetch({ signal: ctrl.signal })

        if (!done) {
          setMsg('준비 완료')
          setTimeout(() => { if (!done) onFinish()}, 250)
        }
      } catch (_) {
        // 실패/타임아웃 → 폴백: 약간 기다렸다가 넘어감
        setMsg('오프라인 모드로 시작합니다…')
        setTimeout(() => { if (!done) onFinish() }, 800)
      }
    }

    run()

    return () => {
      done = true
      ctrl.abort()
    }
  }, [onFinish])

  return (
    <div className="app-mobile-frame bg-white flex items-center justify-center">
      <div className="text-center">
        <img src={logo} alt="logo" className="w-16 h-16 mx-auto mb-4 shadow-sm" />
        <h1 className="text-2xl font-bold tracking-tight">MOSAJO</h1>
        <p className="text-sm text-gray-500 mt-1">종목 PER 예측 서비스</p>
        <div className="mt-6 flex items-center justify-center gap-2 text-gray-600">
          <span className="spinner" aria-label="로딩 중" />
          <span className="text-sm">데이터 로딩 중…</span>
        </div>
      </div>
    </div>
  )
}
