import React, { useEffect } from 'react'
import './Splash.css'
import logo from '../assets/logo.png'

export default function Splash({ onFinish = () => {} }) {
  useEffect(() => {
    const t = setTimeout(onFinish, 1200)
    return () => clearTimeout(t)
  }, [onFinish])

  return (
    <div className="app-mobile-frame bg-white flex items-center justify-center">
      <div className="text-center">
        <img src={logo} alt="logo" className="w-16 h-16 mx-auto mb-4 shadow-sm" />
        <h1 className="text-2xl font-bold tracking-tight">MOSAJO</h1>
        <p className="text-sm text-gray-500 mt-1">주식 분석 서비스</p>
        <div className="mt-6 flex items-center justify-center gap-2 text-gray-600">
          <span className="spinner" aria-label="로딩 중" />
          <span className="text-sm">데이터 로딩 중…</span>
        </div>
      </div>
    </div>
  )
}
