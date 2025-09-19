'use client'

import Image from "next/image";
import Link from "next/link";

export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-8">
      <div className="max-w-4xl mx-auto text-center">
        <div className="flex items-center justify-center gap-4 mb-8">
          <Image
            className="dark:invert"
            src="/next.svg"
            alt="Next.js logo"
            width={180}
            height={38}
            priority
          />
          <span className="text-2xl font-bold">Stock Consultant AI</span>
        </div>

        <h1 className="text-5xl font-bold mb-6 bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
          AI Portfolio Analysis
        </h1>
        
        <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
          Get instant portfolio analysis powered by our multi-agent AI system. 
          Simply describe your holdings in natural language.
        </p>
        
        <Link
          href="/chat"
          className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold py-4 px-8 rounded-full text-lg transition-colors shadow-lg hover:shadow-xl"
        >
          🤖 Start Chat Analysis
        </Link>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-16">
          <div className="bg-white p-6 rounded-xl shadow-md">
            <div className="text-3xl mb-3">📊</div>
            <h3 className="font-semibold text-lg mb-2">Technical Analysis</h3>
            <p className="text-gray-600">Advanced chart patterns, indicators, and price action analysis</p>
          </div>
          <div className="bg-white p-6 rounded-xl shadow-md">
            <div className="text-3xl mb-3">📰</div>
            <h3 className="font-semibold text-lg mb-2">News Intelligence</h3>
            <p className="text-gray-600">Real-time news sentiment and market impact analysis</p>
          </div>
          <div className="bg-white p-6 rounded-xl shadow-md">
            <div className="text-3xl mb-3">⚖️</div>
            <h3 className="font-semibold text-lg mb-2">Risk Assessment</h3>
            <p className="text-gray-600">Portfolio risk metrics and diversification recommendations</p>
          </div>
        </div>

        <p className="text-gray-500 mt-8">
          Try queries like: "Analyze my portfolio: 10 AAPL, 5 TSLA" or "I have 100 MSFT shares"
        </p>
      </div>
    </div>
  );
}
