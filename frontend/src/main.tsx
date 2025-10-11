import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.tsx'
import './index.css'
import { csrfService } from './services/csrfService'

// Initialize CSRF token on app load
csrfService.fetchToken().catch((error) => {
  console.error('Failed to initialize CSRF token:', error)
})

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
