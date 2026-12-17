import '@fontsource/be-vietnam-pro/vietnamese-400.css'
import '@fontsource/be-vietnam-pro/latin-400.css'
import '@fontsource/be-vietnam-pro/vietnamese-500.css'
import '@fontsource/be-vietnam-pro/latin-500.css'
import '@fontsource/be-vietnam-pro/vietnamese-600.css'
import '@fontsource/be-vietnam-pro/latin-600.css'
import '@fontsource/be-vietnam-pro/vietnamese-700.css'
import '@fontsource/be-vietnam-pro/latin-700.css'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import './index.css'
import App from './App'
import { AuthProvider } from './auth'
import { ToastProvider } from './components/ui'
import { I18nProvider } from './i18n'
import { API } from './api'
import { preload } from './routes'
import { applyLang, initialLang, loadDict } from './i18n/store'

// Wake the serverless API as early as possible so its cold start overlaps with the user typing / reading
if (/^\/(login|register|app|bank)?$|^\/(login|register)/.test(location.pathname)) fetch(`${API}/ping`, { cache: 'no-store' }).catch(() => {})
// On the auth pages, fetch the dashboard chunk while idle so the post login navigation is instant
if (/^\/(login|register)/.test(location.pathname)) (window.requestIdleCallback ?? setTimeout)(() => preload('/app'))

const lang = initialLang()
loadDict(lang).then(dict => {
  applyLang(lang, dict)
  createRoot(document.getElementById('root')!).render(
    <StrictMode><I18nProvider lang={lang} dict={dict}><BrowserRouter><AuthProvider><ToastProvider><App /></ToastProvider></AuthProvider></BrowserRouter></I18nProvider></StrictMode>,
  )
})
