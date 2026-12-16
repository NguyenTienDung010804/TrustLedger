// Route chunk loaders shared by App (lazy) and Layout (prefetch on hover/idle)
export const loaders = {
  '/app': () => import('./pages/Dashboard'),
  '/app/upload': () => import('./pages/Upload'),
  '/app/transactions': () => import('./pages/Transactions'),
  '/app/forecast': () => import('./pages/Forecast'),
  '/app/health': () => import('./pages/Health'),
  '/app/trust': () => import('./pages/Trust'),
  '/app/passport': () => import('./pages/Passport'),
  '/app/books': () => import('./pages/Books'),
  '/app/consent': () => import('./pages/Consent'),
  '/app/assistant': () => import('./pages/Assistant'),
  '/app/agents': () => import('./pages/Agents'),
  '/bank': () => import('./pages/Bank'),
} as const
export type RoutePath = keyof typeof loaders
export const preload = (to: string) => { const l = loaders[to as RoutePath]; if (l) l().catch(() => {}) }
export const warmRoutes = () => Object.values(loaders).forEach(l => l().catch(() => {}))
