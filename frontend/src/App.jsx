import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import VerifyPage from './pages/VerifyPage'
import HistoryPage from './pages/HistoryPage'
import AnalyticsPage from './pages/AnalyticsPage'

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#FAF9F6] text-[#121814]">
        <Navbar />
        <main className="mx-auto max-w-6xl px-5 py-10 sm:px-8 sm:py-14">
          <Routes>
            <Route path="/" element={<VerifyPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
          </Routes>
        </main>
        <footer className="border-t border-[#DFDDD4] bg-[#F3F1EC]">
          <div className="mx-auto flex max-w-6xl flex-wrap items-baseline justify-between gap-4 px-5 py-6 text-xs text-[#657268] sm:px-8">
            <p>
              VeritasAI checks submitted claims against indexed scientific abstracts using
              retrieval and natural language inference.
            </p>
            <p className="font-mono text-[11px] uppercase tracking-[0.08em]">
              SciFact Corpus · ChromaDB · DeBERTa NLI
            </p>
          </div>
        </footer>
      </div>
    </BrowserRouter>
  )
}
