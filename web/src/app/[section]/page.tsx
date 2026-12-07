import Dashboard from "@/components/dashboard";
import { notFound } from "next/navigation";

const sections = new Set(["explore", "forecast", "prioritize", "simulator", "planner", "backtest", "copilot"]);

export default async function SectionPage({ params }: { params: Promise<{ section: string }> }) {
  const { section } = await params;
  if (!sections.has(section)) notFound();
  return <Dashboard section={section} />;
}
