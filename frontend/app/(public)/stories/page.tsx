import React from "react";
import { EverydayScenariosSection } from "@/components/public/EverydayScenariosSection";
import { EmergencyCard } from "@/components/ui/EmergencyCard";

export default function EverydayScenariosIndexPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 space-y-10">
      <EverydayScenariosSection backContext="stories" />
      <EmergencyCard compact />
    </div>
  );
}
