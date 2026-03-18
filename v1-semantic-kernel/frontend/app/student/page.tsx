"use client";

import { useState, useRef, useEffect } from "react";
import Link from "next/link";

interface Message {
  role: "user" | "assistant";
  content: string;
  plugin?: string;
  classifier_category?: string;
}

export default function StudentPage() {
  const [sessionId, setSessionId] = useState<string>("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [showInfo, setShowInfo] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Start session on mount
  useEffect(() => {
    startSession();
  }, []);

  // Scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const startSession = async () => {
    try {
      const res = await fetch("/api/session/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ student_name: "Student" }),
      });
      const data = await res.json();
      setSessionId(data.session_id);
      setMessages([
        { role: "assistant", content: data.welcome },
      ]);
    } catch (err) {
      console.error("Failed to start session:", err);
    }
  };

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || !sessionId) return;

    const userMessage = input;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMessage }]);
    setLoading(true);

    try {
      const res = await fetch(`/api/session/${sessionId}/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMessage }),
      });
      const data = await res.json();
      
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.response,
          plugin: data.plugin_invoked,
          classifier_category: data.classifier_category,
        },
      ]);
    } catch (err) {
      console.error("Failed to send message:", err);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "Sorry, something went wrong. Please try again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container h-screen flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between py-4 border-b border-gray-700">
        <div>
          <Link href="/" className="text-blue-400 hover:text-blue-300 text-sm mb-1 block">
            ← Back to home
          </Link>
          <h1 className="text-2xl font-bold">Student Tutor (Semantic Kernel)</h1>
          <p className="text-sm text-gray-400">Session: {sessionId?.slice(0, 8)}...</p>
        </div>
        <button
          onClick={() => setShowInfo(!showInfo)}
          className="px-3 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm"
        >
          {showInfo ? "Hide Info" : "Show Info"}
        </button>
      </div>

      <div className="flex-1 flex gap-4 py-4 overflow-hidden">
        {/* Chat */}
        <div className="flex-1 flex flex-col">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto mb-4 space-y-4">
            {messages.map((msg, i) => (
              <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-lg px-4 py-3 rounded ${
                    msg.role === "user"
                      ? "bg-blue-600 text-white"
                      : "bg-gray-700 text-gray-100"
                  }`}
                >
                  <p>{msg.content}</p>
                  {msg.plugin && (
                    <p className="text-xs mt-2 opacity-75">
                      🔧 Plugin: <code>{msg.plugin}</code>
                    </p>
                  )}
                  {msg.classifier_category && (
                    <p className="text-xs mt-1 opacity-75">
                      📁 Category: <code>{msg.classifier_category}</code>
                    </p>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="bg-gray-700 px-4 py-3 rounded text-gray-300">
                  Thinking...
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <form onSubmit={sendMessage} className="flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a math, history, or English question..."
              className="flex-1 px-4 py-2 bg-gray-700 border border-gray-600 rounded text-white placeholder-gray-400 focus:outline-none focus:border-blue-500"
              disabled={loading}
            />
            <button
              type="submit"
              className="px-6 py-2 bg-green-600 hover:bg-green-700 disabled:bg-gray-600 text-white font-semibold rounded"
              disabled={loading}
            >
              Send
            </button>
          </form>
        </div>

        {/* Info Panel */}
        {showInfo && (
          <div className="w-64 bg-gray-800 border border-gray-700 rounded p-4 text-sm text-gray-300 overflow-y-auto">
            <h3 className="font-bold mb-3 text-white">SK Architecture Info</h3>
            <div className="space-y-3">
              <div>
                <p className="font-semibold text-blue-300">Orchestrator</p>
                <p className="text-xs text-gray-400">
                  ChatCompletionAgent with all plugins registered. Routes via function calling.
                </p>
              </div>
              <div>
                <p className="font-semibold text-blue-300">Classifier</p>
                <p className="text-xs text-gray-400">
                  Haiku (Claude) — outside kernel. Categorizes Q before orchestrator.
                </p>
              </div>
              <div>
                <p className="font-semibold text-blue-300">Plugins</p>
                <p className="text-xs text-gray-400">
                  @kernel_function decorators: math, history, english, guardrail, escalation.
                </p>
              </div>
              <div>
                <p className="font-semibold text-blue-300">Caching</p>
                <p className="text-xs text-gray-400">
                  Prompt-level cache_seed. Identical text = cache hit. No similarity matching.
                </p>
              </div>
              <div>
                <p className="font-semibold text-blue-300">Guardrail</p>
                <p className="text-xs text-gray-400">
                  Must be explicitly invoked. Not always-on. (Phase 2 uses middleware.)
                </p>
              </div>
            </div>
            <hr className="my-3 border-gray-700" />
            <p className="text-xs text-gray-500">
              This UI shows SK limitations. Phase 2 frontend will show cleaner agent delegation.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
