import { useState } from 'react'
import { Toaster, toast } from 'sonner'
import Home from './pages/Home'
import Dashboard from './pages/Dashboard'

function App() {
  const [analysisData, setAnalysisData] = useState(null)

  const handleAnalysisComplete = (data) => {
    setAnalysisData(data)
  }

  const handleReset = () => {
    setAnalysisData(null)
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 font-sans selection:bg-blue-500/30">
      <Toaster position="top-right" richColors />

      {!analysisData ? (
        <Home onAnalysisComplete={handleAnalysisComplete} />
      ) : (
        <Dashboard data={analysisData} onBack={handleReset} />
      )}
    </div>
  )
}

export default App
