"use client";
import React, { useState } from 'react';
import { 
  Search, TrendingUp, AlertCircle, Zap, Activity, 
  ArrowUpRight, ArrowDownRight, BarChart3, Target, Info, Clock, Layers
} from 'lucide-react';
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, 
  Tooltip, ResponsiveContainer, ReferenceLine 
} from 'recharts';

export default function StockDashboard() {
  const [ticker, setTicker] = useState("");
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const fetchStock = async () => {
    if (!ticker) return;
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`http://localhost:8000/stock/${ticker}`);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Stock not found");
      }
      const result = await response.json();
      setData(result);
    } catch (err: any) {
      setError(err.message);
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  const formatNumber = (num: number | null) => {
    if (num === null || num === undefined || num === 0) return "N/A";
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num.toString();
  };

  // Helper for dynamic colors
  const getSignalColor = (signal: string) => {
    if (signal === 'BULLISH') return 'text-emerald-500 bg-emerald-50';
    if (signal === 'BEARISH') return 'text-rose-500 bg-rose-50';
    return 'text-slate-400 bg-slate-100';
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-slate-900 font-sans p-4 md:p-10">
      {/* Top Navigation Bar */}
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center mb-10 gap-6">
        <div className="flex items-center gap-3">
          <div className="bg-blue-600 p-2 rounded-xl shadow-lg shadow-blue-200">
            <TrendingUp className="text-white" size={24} />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-slate-900">OPTISENSE <span className="text-blue-600">AI</span></h1>
            <p className="text-slate-400 text-[10px] font-bold uppercase tracking-widest">Market Intelligence v3.0</p>
          </div>
        </div>
        
        <div className="flex w-full md:w-auto gap-2 bg-white p-2 rounded-2xl shadow-sm border border-slate-200">
          <input 
            type="text" 
            placeholder="Search: RELIANCE.NS, TSLA, AAPL..." 
            className="px-4 py-2 text-sm focus:outline-none bg-transparent w-full md:w-80 font-medium"
            value={ticker}
            onChange={(e) => setTicker(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && fetchStock()}
          />
          <button 
            onClick={fetchStock}
            disabled={loading}
            className="bg-slate-900 hover:bg-blue-600 text-white px-6 py-2 rounded-xl text-xs font-bold transition-all disabled:opacity-50"
          >
            {loading ? "SEARCHING..." : "ANALYZE"}
          </button>
        </div>
      </div>

      {error && (
        <div className="max-w-7xl mx-auto mb-8 p-4 bg-rose-50 border border-rose-100 text-rose-600 rounded-2xl flex items-center gap-3 animate-in fade-in zoom-in duration-300">
          <AlertCircle size={18}/> <span className="font-bold text-xs uppercase tracking-tight">{error}</span>
        </div>
      )}

      {data && (
        <div className="max-w-7xl mx-auto grid grid-cols-12 gap-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
          
          <div className="col-span-12 lg:col-span-8 space-y-8">
            
            {/* Price Visualization */}
            <div className="bg-white p-8 rounded-[2rem] border border-slate-200 shadow-sm relative">
              <div className="flex justify-between items-start mb-10">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                     <span className="text-xs font-bold text-blue-600 bg-blue-50 px-2 py-0.5 rounded-md uppercase tracking-wider">{data.source.replace('_', ' ')}</span>
                  </div>
                  <h2 className="text-4xl font-black text-slate-900 tracking-tighter">{data.symbol}</h2>
                  <div className="flex items-center gap-4 mt-2">
                    <span className="text-3xl font-mono font-bold text-slate-800">
                        {data.currency || '₹'}{data.market_data.current_price?.toLocaleString()}
                    </span>
                    <div className={`flex items-center text-xs font-black px-3 py-1 rounded-full uppercase ${getSignalColor(data.fo_analysis.signal)}`}>
                      {data.fo_analysis.signal}
                    </div>
                  </div>
                </div>
                <div className="hidden md:block text-right">
                    <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Predicted Target</p>
                    <p className="text-2xl font-mono font-bold text-blue-600">
                        {data.currency || '₹'}{data.fo_analysis.predicted_target?.toLocaleString() || "N/A"}
                    </p>
                </div>
              </div>

              <div className="h-[300px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.chart_history}>
                    <defs>
                      <linearGradient id="colorPrice" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#2563eb" stopOpacity={0.1}/>
                        <stop offset="95%" stopColor="#2563eb" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                    <XAxis dataKey="time" axisLine={false} tickLine={false} tick={{fontSize: 9, fontWeight: 700, fill: '#cbd5e1'}} />
                    <YAxis hide domain={['auto', 'auto']} />
                    <Tooltip 
                        contentStyle={{borderRadius: '12px', border: 'none', boxShadow: '0 4px 12px rgba(0,0,0,0.05)', fontSize: '12px', fontWeight: 'bold'}}
                        cursor={{ stroke: '#2563eb', strokeWidth: 1 }}
                    />
                    <Area type="stepAfter" dataKey="price" stroke="#2563eb" strokeWidth={2.5} fillOpacity={1} fill="url(#colorPrice)" />
                    {data.fo_analysis.predicted_target && (
                        <ReferenceLine y={data.fo_analysis.predicted_target} stroke="#2563eb" strokeDasharray="4 4" />
                    )}
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Option Chain (Simplified) */}
            <div className="bg-white rounded-[2rem] border border-slate-200 shadow-sm overflow-hidden">
              <div className="px-8 py-6 border-b border-slate-50 flex justify-between items-center bg-white">
                <h3 className="font-bold text-sm uppercase tracking-widest text-slate-400 flex items-center gap-2">
                    <Layers size={16} /> Derivative Chain
                </h3>
                <span className="text-[10px] font-bold text-slate-300">NEAREST EXPIRY</span>
              </div>
              
              <div className="max-h-[380px] overflow-y-auto">
                <table className="w-full text-left">
                  <thead className="sticky top-0 bg-white text-[9px] font-bold uppercase text-slate-400 border-b border-slate-50">
                    <tr>
                      <th className="px-8 py-4">CE VOLUME</th>
                      <th className="px-8 py-4">LTP</th>
                      <th className="px-8 py-4 text-center bg-slate-50/50">STRIKE</th>
                      <th className="px-8 py-4 text-right">LTP</th>
                      <th className="px-8 py-4 text-right">PE VOLUME</th>
                    </tr>
                  </thead>
                  <tbody className="text-xs font-bold">
                    {data.option_chain && data.option_chain.length > 0 ? (
                      data.option_chain.map((row: any, i: number) => (
                        <tr key={i} className="border-b border-slate-50 hover:bg-slate-50 transition-colors">
                          <td className="px-8 py-4 font-mono text-slate-400">{formatNumber(row.CE_vol)}</td>
                          <td className="px-8 py-4 text-emerald-500">{data.currency}{row.CE_price?.toFixed(1) || "N/A"}</td>
                          <td className="px-8 py-4 text-center bg-slate-50/30 font-black text-slate-900">{row.strike}</td>
                          <td className="px-8 py-4 text-right text-rose-500">{data.currency}{row.PE_price?.toFixed(1) || "N/A"}</td>
                          <td className="px-8 py-4 text-right font-mono text-slate-400">{formatNumber(row.PE_vol)}</td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan={5} className="py-20 text-center text-slate-300 font-bold uppercase tracking-widest text-[10px]">
                          Exchange Connectivity Lost: Live Chain Unavailable
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="col-span-12 lg:col-span-4 space-y-8">
            {/* Quick Metrics */}
            <div className="grid grid-cols-2 gap-4">
              {[
                { label: 'PCR', val: data.market_data.pcr ? data.market_data.pcr.toFixed(2) : "N/A" },
                { label: 'IV', val: data.market_data.iv ? `${(data.market_data.iv * 100).toFixed(1)}%` : "N/A" },
                { label: 'OI', val: formatNumber(data.market_data.oi) },
                { label: 'VOLA', val: data.fo_analysis.forecasted_volatility || "N/A" },
              ].map((m, i) => (
                <div key={i} className="bg-white p-6 rounded-[2rem] border border-slate-200 shadow-sm flex flex-col justify-center">
                  <p className="text-[10px] font-bold uppercase tracking-widest text-slate-300 mb-1">{m.label}</p>
                  <p className="text-xl font-bold text-slate-900">{m.val}</p>
                </div>
              ))}
            </div>

            {/* AI Recommendation Play */}
            <div className="bg-slate-900 p-8 rounded-[2.5rem] shadow-2xl relative overflow-hidden group">
              <div className="absolute top-0 right-0 p-4 opacity-10">
                <Zap size={80} />
              </div>
              <div className="relative z-10">
                <p className="text-[10px] font-black text-blue-400 uppercase tracking-[0.2em] mb-4">AI Execution Logic</p>
                <h3 className="text-2xl font-bold text-white mb-2 leading-tight">{data.fo_analysis.recommended_strategy}</h3>
                <p className="text-slate-400 text-xs leading-relaxed mb-8 font-medium">
                  {data.source === "no_data_available" 
                    ? "Model is in idle mode. Live exchange feed required for execution." 
                    : `LSTM analysis detects ${data.fo_analysis.signal.toLowerCase()} momentum.`
                  }
                </p>
                <button 
                  disabled={data.source === "no_data_available"}
                  className="w-full bg-blue-600 hover:bg-blue-500 text-white py-4 rounded-2xl font-bold text-xs transition-all disabled:opacity-20"
                >
                  SEND ORDER TO TERMINAL
                </button>
              </div>
            </div>

            {/* Sentiment Meter */}
            <div className="bg-white p-8 rounded-[2.5rem] border border-slate-200 shadow-sm">
              <h3 className="font-bold text-[10px] tracking-widest uppercase text-slate-300 mb-6">Market Sentiment</h3>
              {data.market_data.pcr ? (
                <div className="space-y-4">
                  <div className="flex justify-between text-[10px] font-bold text-slate-400">
                    <span>PUTS</span>
                    <span>CALLS</span>
                  </div>
                  <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden flex">
                    <div className="bg-rose-500 h-full" style={{ width: `${(data.market_data.pcr / (1 + data.market_data.pcr)) * 100}%` }}></div>
                    <div className="bg-emerald-500 h-full" style={{ width: `${(1 / (1 + data.market_data.pcr)) * 100}%` }}></div>
                  </div>
                  <p className="text-[10px] text-center text-slate-400 font-medium">Based on Cumulative Open Interest</p>
                </div>
              ) : (
                <div className="py-6 text-center">
                    <p className="text-[10px] text-slate-300 font-bold uppercase">Sentiment Data Locked</p>
                </div>
              )}
            </div>

          </div>
        </div>
      )}
    </div>
  );
}