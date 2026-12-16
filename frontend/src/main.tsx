import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import './index.css'
import App from './App'
import { AuthProvider } from './auth'
import { ToastProvider } from './components/ui'
import { I18nProvider } from './i18n'
import { applyLang, initialLang, loadDict } from './i18n/store'

const lang = initialLang()
loadDict(lang).then(dict => {
  applyLang(lang, dict)
  createRoot(document.getElementById('root')!).render(
    <StrictMode><I18nProvider lang={lang} dict={dict}><BrowserRouter><AuthProvider><ToastProvider><App /></ToastProvider></AuthProvider></BrowserRouter></I18nProvider></StrictMode>,
  )
})
