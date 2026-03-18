"use client";

import Link from "next/link";

export default function Home() {
  return (
    <div className="container">
      <div className="max-w-2xl mx-auto py-16">
        {/* Header */}
        <div className="mb-12">
          <h1 className="text-4xl font-bold mb-2">Student Tutor v1</h1>
          <p className="text-gray-400 text-lg">
            Phase 1: Built with <strong>Semantic Kernel</strong>
          </p>
        </div>

        {/* Status Badge */}
        <div className="bg-blue-900 border border-blue-700 px-4 py-3 rounded mb-8">
          <p className="text-sm text-blue-200">
            This is a reference implementation of the <strong>old architecture</strong> using Semantic Kernel.
            See Phase 2 for the migration to Microsoft Agent Framework.
          </p>
        </div>

        {/* Main CTA */}
        <div className="mb-12">
          <Link
            href="/student"
            className="inline-block px-6 py-3 bg-green-600 hover:bg-green-700 text-white font-semibold rounded mb-4"
          >
            Start Tutoring Session
          </Link>
          <p className="text-gray-400">→ Chat with the SK tutor</p>
        </div>

        {/* Architecture Info */}
        <div className="space-y-6">
          <section>
            <h2 className="text-2xl font-semibold mb-3">Architecture (Phase 1)</h2>
            <ul className="space-y-2 text-gray-300">
              <li>✓ <strong>Orchestrator:</strong> SK ChatCompletionAgent with all plugins</li>
              <li>✓ <strong>Plugins:</strong> @kernel_function decorators (math, history, english, guardrail, escalation)</li>
              <li>✓ <strong>Classifier:</strong> Separate Haiku classifier (raw Anthropic SDK, outside SK)</li>
              <li>✓ <strong>Caching:</strong> SK prompt-level caching with cache_seed (identical prompts only)</li>
              <li>✓ <strong>Guardrail:</strong> Callable plugin (must be explicitly invoked in orchestrator)</li>
            </ul>
          </section>

          <section>
            <h2 className="text-2xl font-semibold mb-3">Known Limitations (SK)</h2>
            <ul className="space-y-2 text-gray-300">
              <li>
                <strong>❌ No integrated triage:</strong> Classifier lives outside kernel (raw SDK).
                SK has no clean routing agent concept.
              </li>
              <li>
                <strong>❌ Monolithic orchestrator:</strong> Accumulates all plugins. No separation of concerns.
              </li>
              <li>
                <strong>❌ Prompt-level caching only:</strong> cache_seed matches exact prompts.
                "What is 2+2" ≠ "two plus two". No semantic similarity.
              </li>
              <li>
                <strong>❌ Guardrail is callable, not always-on:</strong> If orchestrator forgets to invoke
                guardrail.check_content, content goes unchecked.
              </li>
            </ul>
          </section>

          <section className="bg-amber-900 border border-amber-700 px-4 py-4 rounded">
            <h2 className="text-xl font-semibold mb-3 text-amber-200">Next Steps: Phase 2</h2>
            <p className="text-amber-100 mb-3">
              See how Agent Framework fixes these limitations:
            </p>
            <ul className="space-y-1 text-amber-100 text-sm">
              <li>→ First-class Triage agent (with zero tools)</li>
              <li>→ Specialist agents as standalone agents</li>
              <li>→ SemanticCacheMiddleware (vector similarity ≥ 0.92)</li>
              <li>→ AgentMiddleware for always-on guardrails</li>
            </ul>
          </section>
        </div>

        {/* Footer */}
        <div className="mt-16 pt-8 border-t border-gray-700 text-center text-gray-400">
          <p className="text-sm">
            Phase 1 (Semantic Kernel) — Migration guide for developers
          </p>
        </div>
      </div>
    </div>
  );
}
