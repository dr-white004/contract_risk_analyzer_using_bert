import { useState } from 'react'
import { motion } from 'framer-motion'
import { ShieldAlert, FileText, Upload, CheckCircle2 } from 'lucide-react'
import { toast } from 'sonner'
import { analyzeContract } from '../services/api'
import Loader from '../components/UI/Loader'

const Home = ({ onAnalysisComplete }) => {
    const [isUploading, setIsUploading] = useState(false)
    const [file, setFile] = useState(null)

    const handleFileChange = (e) => {
        const selectedFile = e.target.files[0]
        if (selectedFile) {
            setFile(selectedFile)
        }
    }

    const handleUpload = async () => {
        if (!file) {
            toast.error('Please select a file first')
            return
        }

        setIsUploading(true)
        const promise = analyzeContract(file)

        toast.promise(promise, {
            loading: 'Analyzing contract with AI...',
            success: (data) => {
                console.log('API Response Data:', data)
                onAnalysisComplete(data)
                return 'Analysis complete!'
            },
            error: 'Analysis failed. Please try again.',
        })

        try {
            await promise
        } catch (err) {
            setIsUploading(false)
        }
    }

    return (
        <div className="max-w-4xl mx-auto px-4 py-20 flex flex-col items-center justify-center min-h-[90vh]">
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="text-center mb-12"
            >
                <div className="flex items-center justify-center mb-6">
                    <div className="p-4 bg-blue-600 rounded-2xl shadow-lg shadow-blue-500/20">
                        <ShieldAlert className="w-12 h-12 text-white" />
                    </div>
                </div>
                <h1 className="text-5xl font-extrabold tracking-tight mb-4 bg-gradient-to-r from-white to-slate-400 bg-clip-text text-transparent">
                    Contract Risk Guard
                </h1>
                <p className="text-xl text-slate-400 max-w-2xl mx-auto">
                    Upload your employment contract and let our fine-tuned AI detect risky clauses,
                    hidden liabilities, and ambiguous language in seconds.
                </p>
            </motion.div>

            <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.1 }}
                className="w-full bg-slate-800/50 border border-slate-700 rounded-3xl p-8 backdrop-blur-xl shadow-2xl"
            >
                <div
                    className={`border-2 border-dashed rounded-2xl p-12 transition-all flex flex-col items-center justify-center cursor-pointer
            ${file ? 'border-blue-500 bg-blue-500/5' : 'border-slate-600 hover:border-slate-500 hover:bg-slate-700/30'}`}
                    onClick={() => document.getElementById('file-upload').click()}
                >
                    <input
                        id="file-upload"
                        type="file"
                        className="hidden"
                        accept=".pdf,.docx,.txt"
                        onChange={handleFileChange}
                    />

                    {file ? (
                        <div className="text-center">
                            <CheckCircle2 className="w-16 h-16 text-blue-500 mx-auto mb-4" />
                            <p className="text-lg font-medium text-white mb-1">{file.name}</p>
                            <p className="text-sm text-slate-400">{(file.size / 1024).toFixed(1)} KB • Ready for analysis</p>
                        </div>
                    ) : (
                        <div className="text-center">
                            <div className="w-16 h-16 bg-slate-700 rounded-full flex items-center justify-center mx-auto mb-4">
                                <Upload className="w-8 h-8 text-slate-300" />
                            </div>
                            <p className="text-lg font-medium text-slate-200 mb-2">Click to upload your contract</p>
                            <p className="text-sm text-slate-500 italic">Supports PDF, DOCX, and TXT files</p>
                        </div>
                    )}
                </div>

                <div className="mt-8 flex flex-col items-center">
                    <button
                        onClick={handleUpload}
                        disabled={!file || isUploading}
                        className={`w-full max-w-md h-14 rounded-xl font-bold text-lg transition-all flex items-center justify-center gap-2
              ${!file || isUploading
                                ? 'bg-slate-700 text-slate-500 cursor-not-allowed'
                                : 'bg-blue-600 hover:bg-blue-500 text-white shadow-lg shadow-blue-500/25 active:scale-[0.98]'}`}
                    >
                        {isUploading ? <Loader className="w-5 h-5" /> : <FileText className="w-5 h-5" />}
                        {isUploading ? 'Analyzing...' : 'Start Risk Analysis'}
                    </button>

                    <div className="mt-6 flex gap-6 text-sm text-slate-500 uppercase tracking-widest font-semibold">
                        <span>Fine-tuned DistilBERT</span>
                        <span>•</span>
                        <span>Real-time Risk Scoring</span>
                    </div>
                </div>
            </motion.div>
        </div>
    )
}

export default Home
