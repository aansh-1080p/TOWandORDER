"use client";

import { FormEvent, useEffect, useState } from "react";
import { BookOpenText, Search, Send, ShieldCheck, Trash2, UserRound } from "lucide-react";
import { API, datasetHeaders, formatDate, getData } from "@/lib/api";
import { Button } from "@/components/ui/button";
import Link from "next/link";

type Reply = {
  text: string;
  columns: string[];
  rows: Record<string, unknown>[];
  engine: string;
  plan: { intent: string; params: Record<string, unknown> } | null;
  evidence: { artifacts: string[]; data_end: string; definition: string; filters: Record<string, unknown>;
    explore_path: string; limitations: string; policy_weights: Record<string, number> | null };
};
type Message = { role: "user" | "assistant"; text: string; reply?: Reply };
type Info = { suggestions: string[]; mode: string; data_end: string; evaluation: { cases: number; passed: number; top_result_matches_artifact: boolean; scope: string } | null };

const fallbackSuggestions = [
  "Show the top 10 illegal parking zones",
  "Where should we deploy in the evening (de-biased)?",
  "How many violations in KR Market Junction?",
  "What happens if we increase enforcement by 20%?",
];

function readable(value: unknown) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number") return new Intl.NumberFormat("en-IN", { maximumFractionDigits: 1 }).format(value);
  return String(value);
}

export default function CopilotView() {
  const [info, setInfo] = useState<Info | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getData<Info>("/api/copilot").then(setInfo).catch(() => setInfo(null));
  }, []);

  async function ask(raw: string) {
    const prompt = raw.trim();
    if (prompt.length < 3 || busy) return;
    setMessages(previous => [...previous, { role: "user", text: prompt }]);
    setQuestion("");
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${API}/api/copilot`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...datasetHeaders() },
        body: JSON.stringify({ question: prompt }),
      });
      if (!response.ok) throw new Error(`The Copilot service returned ${response.status}`);
      const reply = await response.json() as Reply;
      setMessages(previous => [...previous, { role: "assistant", text: reply.text, reply }]);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not answer this question.");
    } finally {
      setBusy(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void ask(question);
  }

  return <div className="copilot-layout">
    <div className="copilot-main panel">
      <div className="copilot-heading"><div className="copilot-icon"><Search size={23}/></div><div><span className="eyebrow">THE QUERY DESK</span><h2>Question the record</h2></div><span className="copilot-mode">{info?.mode || "grounded analytics"}</span></div>
      <div className="copilot-thread" aria-live="polite">
        {messages.length === 0 && <div className="copilot-welcome"><div className="copilot-welcome-mark">?</div><h3>Start with a place, shift, or metric.</h3><p>Ask about a junction, a blind spot, or a patrol choice. Each reply opens onto its source and assumptions.</p></div>}
        {messages.map((message, index) => <div className={`chat-message ${message.role}`} key={`${index}-${message.role}`}><div className="chat-avatar">{message.role === "assistant" ? <BookOpenText size={17}/> : <UserRound size={17}/>}</div><div className="chat-body"><div className="chat-role">{message.role === "assistant" ? "Tow&Order / records" : "Your question"}</div><p>{message.text.replace(/\*\*/g, "").replace(/(?<!\*)\*(?!\*)/g, "")}</p>{message.reply && message.reply.rows.length > 0 && <div className="table-wrap chat-table"><table><thead><tr>{message.reply.columns.map(column => <th key={column}>{column.replaceAll("_", " ")}</th>)}</tr></thead><tbody>{message.reply.rows.map((row, i) => <tr key={i}>{message.reply!.columns.map(column => <td key={column}>{readable(row[column])}</td>)}</tr>)}</tbody></table></div>}{message.reply && <div className="chat-source"><ShieldCheck size={13}/> {message.reply.engine}{message.reply.plan ? ` · ${message.reply.plan.intent}` : ""}</div>}{message.reply?.evidence && <details className="chat-evidence"><summary>View sources and assumptions</summary><div><strong>Source artifact{message.reply.evidence.artifacts.length > 1 ? "s" : ""}</strong><span>{message.reply.evidence.artifacts.join(", ")}</span></div><div><strong>Data through</strong><span>{message.reply.evidence.data_end}</span></div><div><strong>How to read this</strong><span>{message.reply.evidence.definition}</span></div>{Object.entries(message.reply.evidence.filters).filter(([,value])=>value!==null).length > 0 && <div><strong>Applied filters</strong><span>{Object.entries(message.reply.evidence.filters).filter(([,value])=>value!==null).map(([key,value])=>`${key}: ${String(value)}`).join(" · ")}</span></div>}<p>{message.reply.evidence.limitations}</p><Link href={message.reply.evidence.explore_path}>Open the supporting view →</Link></details>}</div></div>)}
        {busy && <div className="chat-message assistant"><div className="chat-avatar"><BookOpenText size={17}/></div><div className="chat-body"><div className="chat-role">Tow&Order / records</div><p>Checking the records…</p></div></div>}
      </div>
      {error && <div className="copilot-error" role="alert">{error} <button onClick={() => void ask(messages.filter(m => m.role === "user").at(-1)?.text || "")}>Retry</button></div>}
      <form className="copilot-form" onSubmit={submit}><label className="sr-only" htmlFor="copilot-question">Ask Tow&Order</label><input id="copilot-question" value={question} maxLength={500} onChange={event => setQuestion(event.target.value)} placeholder="Ask about a hotspot or deployment plan…"/><Button type="submit" disabled={busy || question.trim().length < 3} aria-label="Send question"><Send size={17}/></Button></form>
      <div className="copilot-footer"><span>Answers use your ticket records{info?.data_end ? ` through ${formatDate(info.data_end)}` : ""}.</span>{messages.length > 0 && <button onClick={() => {setMessages([]); setError("");}}><Trash2 size={14}/> Clear conversation</button>}</div>
    </div>
    <aside className="copilot-aside"><div className="panel"><span className="eyebrow">SAMPLE QUERIES</span><div className="suggestions">{(info?.suggestions || fallbackSuggestions).map(suggestion => <button key={suggestion} disabled={busy} onClick={() => void ask(suggestion)}>{suggestion}</button>)}</div></div><div className="panel copilot-explainer"><BookOpenText size={24}/><h3>How replies are built</h3><p>A question selects one of the allowed analytics functions. The figures come from Tow&Order artifacts, with source details attached to each reply. Vehicle identifiers are masked here.</p><p className="panel-note">An optional language model can interpret the question; it does not produce the reported numbers.</p></div>{info?.evaluation && <div className="panel copilot-eval"><span className="eyebrow">CHECKS / CURATED SET</span><strong>{info.evaluation.passed}/{info.evaluation.cases}</strong><p>Sample questions routed to their expected analytics function. Top result also checked against the source artifact: {info.evaluation.top_result_matches_artifact ? "passed" : "failed"}.</p><small>{info.evaluation.scope}</small></div>}</aside>
  </div>;
}
