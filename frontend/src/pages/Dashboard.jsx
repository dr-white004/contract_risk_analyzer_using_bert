import { useState, useRef } from 'react'
import { motion } from 'framer-motion'
import {
    ArrowLeft,
    AlertTriangle,
    AlertCircle,
    Info,
    Search,
    Download,
    Terminal,
    FileSearch,
    Zap
} from 'lucide-react'

const Dashboard = ({ data, onBack }) => {
    const [selectedClauseId, setSelectedClauseId] = useState(null)
    const docRef = useRef(null)

    const { summary, flagged_clauses, annotated_text } = data

    const getRiskIcon = (level) => {
        switch (level) {
            case 'HIGH': return <AlertTriangle className="w-5 h-5 text-red-500" />
            case 'MEDIUM': return <AlertCircle className="w-5 h-5 text-amber-500" />
            default: return <Info className="w-5 h-5 text-emerald-500" />
        }
    }

    const getRiskColorClass = (level) => {
        switch (level) {
            case 'HIGH': return 'border-red-500/50 bg-red-500/5'
            case 'MEDIUM': return 'border-amber-500/50 bg-amber-500/5'
            default: return 'border-emerald-500/50 bg-emerald-500/5'
        }
    }

    return (
        <div className="flex flex-col h-screen">
            {/* Top Header */}
            <header className="h-16 border-b border-slate-800 bg-slate-900/80 backdrop-blur-md flex items-center justify-between px-6 shrink-0">
                <div className="flex items-center gap-4">
                    <button
                        onClick={onBack}
                        className="p-2 hover:bg-slate-800 rounded-lg transition-colors group"
                    >
                        <ArrowLeft className="w-5 h-5 text-slate-400 group-hover:text-white" />
                    </button>
                    <div className="flex items-center gap-2">
                        <h2 className="font-bold text-lg tracking-tight">Analysis Results</h2>
                        <span className="px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-400 text-xs font-bold border border-blue-500/30">
                            V1.0.0
                        </span>
                    </div>
                </div>

                <div className="flex items-center gap-3">
                    <div className="flex items-center gap-6 mr-6">
                        <div className="text-center">
                            <p className="text-[10px] text-slate-500 uppercase font-bold">High Risk</p>
                            <p className="text-red-500 font-bold">{summary.high_risk}</p>
                        </div>
                        <div className="text-center">
                            <p className="text-[10px] text-slate-500 uppercase font-bold">Medium</p>
                            <p className="text-amber-500 font-bold">{summary.medium_risk}</p>
                        </div>
                    </div>
                    <button className="flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 rounded-lg text-sm font-semibold transition-all">
                        <Download className="w-4 h-4" /> Export Report
                    </button>
                </div>
            </header>

            {/* Main Content Areas */}
            <div className="flex flex-1 overflow-hidden bg-slate-950">

                {/* Left Panel: Summary & List */}
                <aside className="w-96 border-r border-slate-800 flex flex-col shrink-0 bg-slate-900">
                    <div className="p-6 overflow-y-auto">
                        <div className="mb-8">
                            <h3 className="text-slate-400 text-xs font-bold uppercase tracking-wider mb-4 flex items-center gap-2">
                                <Zap className="w-3 h-3 text-blue-500" /> Executive Summary
                            </h3>
                            <div className="grid grid-cols-2 gap-3">
                                <div className="bg-slate-800/50 p-4 rounded-2xl border border-slate-700">
                                    <p className="text-2xl font-bold">{summary.total_clauses}</p>
                                    <p className="text-xs text-slate-500">Total Clauses</p>
                                </div>
                                <div className="bg-slate-800/50 p-4 rounded-2xl border border-slate-700">
                                    <p className="text-2xl font-bold text-blue-500">{summary.flagged_clauses}</p>
                                    <p className="text-xs text-slate-500">Flagged</p>
                                </div>
                            </div>
                        </div>

                        <div>
                            <h3 className="text-slate-400 text-xs font-bold uppercase tracking-wider mb-4 flex items-center gap-2">
                                <AlertTriangle className="w-3 h-3 text-red-500" /> Risk Breakdown
                            </h3>
                            <div className="space-y-3">
                                {flagged_clauses.map((clause) => (
                                    <motion.div
                                        key={clause.clause_id}
                                        whileHover={{ x: 4 }}
                                        onClick={() => setSelectedClauseId(clause.clause_id)}
                                        className={`p-4 rounded-xl border cursor-pointer transition-all ${getRiskColorClass(clause.risk_level)} 
                      ${selectedClauseId === clause.clause_id ? 'ring-2 ring-blue-500 border-transparent shadow-lg shadow-blue-500/10' : ''}`}
                                    >
                                        <div className="flex justify-between items-start mb-2">
                                            <span className="text-[10px] font-bold bg-slate-800 px-2 py-0.5 rounded border border-slate-700">
                                                #{clause.clause_id}
                                            </span>
                                            {getRiskIcon(clause.risk_level)}
                                        </div>
                                        <h4 className="font-bold text-sm mb-1">{clause.clause_type.replace(/_/g, ' ')}</h4>
                                        <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed italic">
                                            "{clause.reason}"
                                        </p>

                                        {clause.ambiguous_terms.length > 0 && (
                                            <div className="mt-3 flex flex-wrap gap-1">
                                                {clause.ambiguous_terms.map(term => (
                                                    <span key={term} className="text-[9px] bg-slate-800 text-slate-400 px-1.5 py-0.5 rounded">
                                                        {term}
                                                    </span>
                                                ))}
                                            </div>
                                        )}
                                    </motion.div>
                                ))}
                            </div>
                        </div>
                    </div>
                </aside>

                {/* Right Panel: Document Viewer */}
                <main className="flex-1 flex flex-col relative overflow-hidden">
                    <div className="absolute top-4 left-1/2 -translate-x-1/2 z-10">
                        <div className="bg-slate-900/90 backdrop-blur px-4 py-2 rounded-full border border-slate-700 shadow-2xl flex items-center gap-3">
                            <div className="flex items-center gap-1.5">
                                <div className="w-2 h-2 rounded-full bg-red-500"></div>
                                <span className="text-[10px] font-bold text-slate-300">HIGH</span>
                            </div>
                            <div className="flex items-center gap-1.5">
                                <div className="w-2 h-2 rounded-full bg-amber-500"></div>
                                <span className="text-[10px] font-bold text-slate-300">MEDIUM</span>
                            </div>
                            <div className="flex items-center gap-1.5">
                                <div className="w-2 h-2 rounded-full bg-emerald-500"></div>
                                <span className="text-[10px] font-bold text-slate-300">LOW</span>
                            </div>
                        </div>
                    </div>

                    <div
                        ref={docRef}
                        className="flex-1 overflow-y-auto p-12 lg:p-24 selection:bg-blue-500/40"
                    >
                        <div className="max-w-3xl mx-auto bg-white text-slate-900 p-16 shadow-2xl rounded-sm min-h-full font-serif leading-relaxed text-lg whitespace-pre-wrap">
                            <div
                                dangerouslySetInnerHTML={{ __html: annotated_text }}
                                className="prose prose-slate lg:prose-lg max-w-none"
                            />
                        </div>
                    </div>

                    {/* Floating Action Button */}
                    <div className="absolute bottom-6 right-8">
                        <button className="bg-blue-600 hover:bg-blue-500 text-white p-4 rounded-full shadow-2xl shadow-blue-500/40 transition-all active:scale-95 group">
                            <FileSearch className="w-6 h-6 group-hover:rotate-12 transition-transform" />
                        </button>
                    </div>
                </main>
            </div>
        </div>
    )
}

export default Dashboard
